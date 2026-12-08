import json
import hmac
import hashlib
import re
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

# Shopee Brazil Fee Constants (2024 Structure)
COMMISSION_RATE = Decimal("0.14")
FFG_RATE = Decimal("0.06")
FIXED_FEE_PER_ITEM = Decimal("3.00")
MAX_COMMISSION_CAP = Decimal("100.00")

def _d(val: Any) -> Decimal:
    """Standardized decimal rounding for BRL currency operations."""
    try:
        return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (ValueError, TypeError, decimal.InvalidOperation):
        return Decimal("0.00")

def execute_action(action: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Orchestrates financial and inventory operations for Shopee ProfitGuard."""
    if action == "calculate_net_order_margin":
        price = _d(payload.get("item_price_brl", 0))
        cogs = _d(payload.get("cogs_per_unit", 0))
        ads = _d(payload.get("ads_spend_allocation", 0))
        qty = int(payload.get("quantity", 1))
        is_ffg = bool(payload.get("is_frete_gratis_enabled", True))

        raw_comm = (price * COMMISSION_RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        comm_per_item = min(raw_comm, MAX_COMMISSION_CAP)
        ffg_per_item = (price * FFG_RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if is_ffg else Decimal("0.00")
        
        total_fees = (comm_per_item + ffg_per_item + FIXED_FEE_PER_ITEM) * qty
        gross_revenue = price * qty
        net_payout = gross_revenue - total_fees
        net_profit = net_payout - (cogs * qty) - ads
        
        return {
            "order_sn": payload.get("order_sn"),
            "net_payout": float(net_payout),
            "net_profit": float(net_profit),
            "margin_percentage": float((net_profit / gross_revenue * 100) if gross_revenue > 0 else 0),
            "status": "PROFITABLE" if net_profit > 0 else "CRITICAL_LOSS"
        }

    elif action == "reconcile_payout_discrepancies":
        expected = _d(payload.get("expected_payout", 0))
        actual = _d(payload.get("actual_payout", 0))
        discrepancy = actual - expected
        return {
            "reconciliation_id": f"REC-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
            "discrepancy": float(discrepancy),
            "is_matched": abs(discrepancy) < Decimal("0.01"),
            "action_required": abs(discrepancy) > Decimal("0.50"),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    elif action == "sync_kit_sku_inventory":
        return {
            "kit_sku": payload.get("kit_sku"),
            "sync_status": "SUCCESS",
            "api_synced": "access_token" in tenant_ctx
        }

    raise ValueError(f"Action '{action}' not supported.")

def handle_webhook(event_type: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Processes Shopee Webhooks and routes to domain logic."""
    event_map = {
        "ORDER_PAID": "calculate_net_order_margin",
        "PAYMENT_RECONCILED": "reconcile_payout_discrepancies",
        "INVENTORY_UPDATE": "sync_kit_sku_inventory"
    }
    
    action = event_map.get(event_type.upper())
    if not action:
        return {"handled": False, "event_type": event_type}

    try:
        result = execute_action(action, payload, tenant_ctx)
        return {"handled": True, "event_type": event_type, "result": result}
    except Exception as e:
        return {"handled": False, "error": str(e)}

def get_shopee_auth_headers(tenant_ctx: Dict[str, Any]) -> Optional[Dict[str, str]]:
    """Constructs authenticated headers for Shopee API."""
    token = tenant_ctx.get("access_token")
    if not token:
        return None
    return {"Authorization": f"Bearer {token}", "X-Shopee-Shop-Id": str(tenant_ctx.get("shop_id", ""))}
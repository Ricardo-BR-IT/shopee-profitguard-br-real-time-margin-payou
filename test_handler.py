import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

def test_calculate_net_order_margin_standard():
    """Verify standard margin calculation with provided sample values."""
    payload = {
        "order_sn": "240512ABC12345",
        "item_price_brl": 150.0,
        "is_frete_gratis_enabled": True,
        "ads_spend_allocation": 12.5,
        "cogs_per_unit": 65.0,
        "quantity": 1
    }
    # Fees: Comm (150*0.14=21) + FFG (150*0.06=9) + Fixed (3) = 33
    # Payout: 150 - 33 = 117
    # Profit: 117 - 65 - 12.5 = 39.5
    result = execute_action("calculate_net_order_margin", payload, {})
    
    assert result["order_sn"] == "240512ABC12345"
    assert result["net_payout"] == 117.00
    assert result["net_profit"] == 39.50
    assert result["status"] == "PROFITABLE"
    assert 26.0 <= result["margin_percentage"] <= 26.4

def test_reconcile_payout_discrepancies_edge_cases():
    """Verify reconciliation logic with exact match and significant discrepancy."""
    ctx = {}
    # Case 1: Exact match
    res1 = execute_action("reconcile_payout_discrepancies", {"expected_payout": 100.0, "actual_payout": 100.0}, ctx)
    assert res1["is_matched"] is True
    assert res1["action_required"] is False
    
    # Case 2: Significant discrepancy
    res2 = execute_action("reconcile_payout_discrepancies", {"expected_payout": 100.0, "actual_payout": 99.0}, ctx)
    assert res2["is_matched"] is False
    assert res2["action_required"] is True
    assert res2["discrepancy"] == -1.0

def test_handle_webhook_integration():
    """Verify webhook routing and successful execution."""
    payload = {"kit_sku": "KIT-001"}
    tenant_ctx = {"access_token": "secret_token"}
    
    response = handle_webhook("INVENTORY_UPDATE", payload, tenant_ctx)
    
    assert response["handled"] is True
    assert response["event_type"] == "INVENTORY_UPDATE"
    assert response["result"]["kit_sku"] == "KIT-001"
    assert response["result"]["api_synced"] is True

def test_boundary_and_invalid_values():
    """Verify resilience against zero values and unsupported actions."""
    # Zero price scenario
    payload = {"item_price_brl": 0, "cogs_per_unit": 0}
    res = execute_action("calculate_net_order_margin", payload, {})
    assert res["net_profit"] == -3.0  # Only fixed fee applies
    assert res["margin_percentage"] == 0
    assert res["status"] == "CRITICAL_LOSS"
    
    # Unsupported action
    with pytest.raises(ValueError, match="Action 'INVALID_ACTION' not supported"):
        execute_action("INVALID_ACTION", {}, {})
        
    # Unknown webhook event
    webhook_res = handle_webhook("UNKNOWN_EVENT", {}, {})
    assert webhook_res["handled"] is False
    assert webhook_res["event_type"] == "UNKNOWN_EVENT"

def test_commission_cap_logic():
    """Verify that commission is capped at 100.00 BRL."""
    # Price 1000 * 0.14 = 140 -> should cap at 100
    payload = {"item_price_brl": 1000.0, "is_frete_gratis_enabled": False, "quantity": 1}
    res = execute_action("calculate_net_order_margin", payload, {})
    # Fees: 100 (cap) + 0 (no ffg) + 3 = 103
    # Payout: 1000 - 103 = 897
    assert res["net_payout"] == 897.00
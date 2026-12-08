# Shopee ProfitGuard BR: Real-Time Margin & Payout Auditor (SHOPEE)

Automates real-time net margin calculation by subtracting complex Shopee fee structures (14% commission + 6% FFG + R$ 3,00 fixed fee) from order payouts, while syncing kit SKU inventory levels via webhook triggers.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/shopee/shopee-profitguard-br-real-time-margin-payou
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/shopee/shopee-profitguard-br-real-time-margin-payou/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/shopee/shopee-profitguard-br-real-time-margin-payou`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/shopee-profitguard-br-real-time-margin-payou/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```

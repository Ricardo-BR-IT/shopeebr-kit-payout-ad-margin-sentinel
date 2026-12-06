# ShopeeBR Kit Payout & Ad Margin Sentinel (SHOPEE)

Automates Brazilian Shopee financial reconciliation by factoring in 14% commission, 6% Free Shipping fee, R$ 4,00 fixed item tax, accurate kit component inventory deduction, and real-time ROAS breakeven thresholds directly from Open API v2 webhooks.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/shopee/shopeebr-kit-payout-ad-margin-sentinel
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/shopee/shopeebr-kit-payout-ad-margin-sentinel/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/shopee/shopeebr-kit-payout-ad-margin-sentinel`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/shopeebr-kit-payout-ad-margin-sentinel/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```

import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

def test_sync_kit_inventory_deduction_default():
    """Test 1: Default sample payload on sync_kit_inventory_deduction."""
    payload = {
        "partner_id": 2005432,
        "shop_id": 987654321,
        "item_sku": "KIT-BELEZA-04",
        "gross_selling_price_brl": 159.9,
        "frete_gratis_programa": True,
        "fixed_tax_per_item_brl": 4.0,
        "ad_spend_brl": 32.5,
        "units_sold": 1
    }
    tenant_ctx = {"access_token": "token_abc123"}
    
    result = execute_action("sync_kit_inventory_deduction", payload, tenant_ctx)
    
    assert result["status"] == "success"
    assert result["action"] == "sync_kit_inventory_deduction"
    assert result["kit_sku"] == "KIT-BELEZA-04"
    assert result["units_sold"] == 1
    assert result["ledger_sync_status"] == "synchronized_atomic"
    
    components = result["component_deductions"]
    assert isinstance(components, list)
    assert len(components) == 3
    
    expected_components = [
        {"component_sku": "SERUM-VITC-30ML", "qty_per_kit": 2, "total_deducted": 2, "warehouse_id": "SP-FULFILLMENT-01"},
        {"component_sku": "PROTECAO-SOLAR-50G", "qty_per_kit": 1, "total_deducted": 1, "warehouse_id": "SP-FULFILLMENT-01"},
        {"component_sku": "NECESSAIRE-BRINDE", "qty_per_kit": 1, "total_deducted": 1, "warehouse_id": "SP-FULFILLMENT-01"},
    ]
    
    for idx, expected in enumerate(expected_components):
        assert components[idx]["component_sku"] == expected["component_sku"]
        assert components[idx]["qty_per_kit"] == expected["qty_per_kit"]
        assert components[idx]["total_deducted"] == expected["total_deducted"]
        assert components[idx]["warehouse_id"] == expected["warehouse_id"]

def test_calculate_breakeven_roas_net_and_reconcile():
    """Test 2: Secondary actions with realistic B2B edge-case values."""
    payload_roas = {
        "gross_selling_price_brl": 250.00,
        "frete_gratis_programa": False,
        "fixed_tax_per_item_brl": 4.00,
        "ad_spend_brl": 45.00,
        "units_sold": 2,
        "item_sku": "KIT-LUXO-01"
    }
    tenant_ctx = {"access_token": "live_token_xyz"}
    
    roas_res = execute_action("calculate_breakeven_roas_net", payload_roas, tenant_ctx)
    assert roas_res["status"] == "success"
    assert roas_res["action"] == "calculate_breakeven_roas_net"
    assert roas_res["item_sku"] == "KIT-LUXO-01"
    assert roas_res["units_sold"] == 2
    assert roas_res["api_sync_status"] == "authenticated_live_ready"
    
    fin = roas_res["financial_breakdown_brl"]
    assert fin["gross_selling_price"] == 500.00
    assert fin["commission_rate_applied"] == 14.00
    assert fin["commission_fee"] == 70.00
    assert fin["fixed_item_tax"] == 8.00
    assert fin["total_marketplace_fees"] == 78.00
    assert fin["net_platform_payout"] == 422.00
    assert fin["ad_spend"] == 45.00
    assert fin["net_profit_after_ads"] == 377.00
    
    metrics = roas_res["ad_metrics"]
    assert metrics["breakeven_roas"] == 1.18
    assert metrics["target_roas_recommended"] == 1.593
    
    payload_recon = {
        "order_sn": "240312BRSHPE02",
        "escrow_amount_brl": 160.00,
        "gross_selling_price_brl": 200.00
    }
    recon_res = execute_action("reconcile_escrow_payout", payload_recon, {})
    assert recon_res["status"] == "success"
    assert recon_res["action"] == "reconcile_escrow_payout"
    assert recon_res["order_sn"] == "240312BRSHPE02"
    assert recon_res["escrow_payout_brl"] == 160.00
    assert recon_res["discrepancy_brl"] == 0.00
    assert recon_res["reconciliation_result"] == "MATCHED"
    assert recon_res["brazil_fiscal_compliance"] == "NFE_LINKED"

def test_handle_webhook_events():
    """Test 3: handle_webhook with realistic shopee webhook event payload."""
    event_types = ["orders/paid", "order.created", "escrow.payout_update", "inventory.low_stock"]
    tenant_ctx = {"access_token": "webhook_tenant_token"}
    
    for ev in event_types:
        payload = {"order_sn": "999888777BR", "gross_selling_price_brl": 100.00}
        webhook_res = handle_webhook(ev, payload, tenant_ctx)
        
        assert webhook_res["handled"] is True
        assert webhook_res["event_type"] == ev
        assert webhook_res["platform"] == "Shopee Brazil"
        assert "action_result" in webhook_res
        assert webhook_res["action_result"]["status"] == "success"
        assert "processed_at" in webhook_res

def test_boundary_zero_and_invalid_values():
    """Test 4: Boundary, zero, or invalid value resilience."""
    with pytest.raises(ValueError, match="Invalid payload type"):
        execute_action("calculate_breakeven_roas_net", "not_a_dict", {})
        
    with pytest.raises(ValueError, match="Invalid tenant_ctx type"):
        execute_action("calculate_breakeven_roas_net", {}, "not_a_dict")

    zero_payload = {
        "gross_selling_price_brl": 0,
        "units_sold": 0,
        "ad_spend_brl": 0,
        "fixed_tax_per_item_brl": 0,
        "frete_gratis_programa": False
    }
    zero_res = execute_action("calculate_breakeven_roas_net", zero_payload, {})
    assert zero_res["status"] == "success"
    fin = zero_res["financial_breakdown_brl"]
    assert fin["gross_selling_price"] == 0.00
    assert fin["net_platform_payout"] == 0.00
    assert fin["net_margin_pct"] == 0.00
    
    metrics = zero_res["ad_metrics"]
    assert metrics["breakeven_roas"] == 99.99

    malformed_payload = {
        "gross_selling_price_brl": "invalid_string_price",
        "units_sold": -5,
        "item_sku": "NON-EXISTENT-KIT"
    }
    fallback_res = execute_action("unknown_action_fallback", malformed_payload, {})
    assert fallback_res["status"] == "success"
    assert fallback_res["action"] == "calculate_breakeven_roas_net"
    assert fallback_res["item_sku"] == "NON-EXISTENT-KIT"
    assert fallback_res["units_sold"] == -5
    
    inv_res = execute_action("sync_kit_inventory_deduction", malformed_payload, {})
    assert inv_res["status"] == "success"
    assert inv_res["kit_sku"] == "NON-EXISTENT-KIT"
    assert inv_res["component_deductions"][0]["component_sku"] == "COMPONENTE-BASE-A"
    assert inv_res["component_deductions"][0]["total_deducted"] == -5
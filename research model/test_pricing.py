from pricing import load_tiers, price_item, price_basket

def test_pricing():
    cfg = load_tiers()["suppliers"]["default"]["items"]
    # Single tier: each item is priced at its list price for any quantity
    assert price_item(49, cfg["seed"])["cost_rs"] == 49 * 210
    assert price_item(50, cfg["seed"])["cost_rs"] == 50 * 210
    # No volume discounts modelled: next_tier is None
    assert price_item(49, cfg["seed"])["next_tier"] is None
    assert price_item(50, cfg["seed"])["next_tier"] is None
    # 200 kg MOP priced at list price (210)
    assert price_item(200, cfg["mop"])["cost_rs"] == 200 * 210
    # zero / negative quantity
    assert price_item(0, cfg["urea"])["cost_rs"] == 0 and price_item(-5, cfg["urea"])["cost_rs"] == 0
    # top tier has no next tier
    assert price_item(1000, cfg["urea"])["next_tier"] is None
    # discount_saving_rs is always 0
    assert price_item(100, cfg["seed"])["discount_saving_rs"] == 0
    # basket skips None
    assert set(price_basket({"seed": 60, "urea": None}, {"items": cfg})) == {"seed"}
    print("all pricing tests passed")

if __name__ == "__main__":
    test_pricing()

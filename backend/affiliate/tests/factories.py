from catalog.models import Category, Product, ProductVariant
from affiliate.models import AffiliateStore, ProductOffer


def make_product(*, name="Test Product", slug="test-product", price="999.00"):
    category, _ = Category.objects.get_or_create(
        slug="affiliate-test-category",
        defaults={"name": "فئة اختبار", "name_en": "Test category"},
    )
    return Product.objects.create(
        name=name, slug=slug, category=category, price=price,
    )


def make_store(*, name="Trusted Shop", slug="trusted-shop", website_url="https://shop.example"):
    return AffiliateStore.objects.create(
        name=name, slug=slug, merchant_key=slug, network=AffiliateStore.Network.DIRECT,
        website_url=website_url, allowed_domains=["track.shop.example"],
    )


def make_offer(*, product=None, store=None, price="50.00", url="https://shop.example/item", **kwargs):
    product = product or make_product()
    store = store or make_store()
    in_stock = kwargs.pop("in_stock", True)
    return ProductOffer.objects.create(
        product=product, store=store, affiliate_url=url, price_sar=price,
        in_stock=in_stock, **kwargs,
    )

import sys
import unittest
from decimal import Decimal
from datetime import datetime
from dataclasses import dataclass
import xml.etree.ElementTree as ET


CATEGORIES = [
    {
        "id": 1,
        "name": "Чай",
        "is_active": True,
    },
    {
        "id": 2,
        "name": "Посуда",
        "is_active": True,
    },
    {
        "id": 3,
        "name": "Подарочные наборы",
        "is_active": False,
    },
]


PRODUCTS = [
    {
        "id": 101,
        "name": 'Чай "Лес & травы" <сбор №1>',
        "slug": "les-i-travy",
        "category_id": 1,
        "price": "490.00",
        "old_price": "590.00",
        "stock": 12,
        "description": "Вкус: мята & чабрец > классический чай",
        "image_url": "https://example.test/media/tea-101.jpg",
        "is_active": True,
    },
    {
        "id": 102,
        "name": "Чайник стеклянный",
        "slug": "glass-teapot",
        "category_id": 2,
        "price": "1500.00",
        "old_price": "1400.00",
        "stock": 0,
        "description": "Стеклянный чайник объёмом 800 мл",
        "image_url": "https://example.test/media/teapot-102.jpg",
        "is_active": True,
    },
    {
        "id": 103,
        "name": "Скрытый товар",
        "slug": "hidden-product",
        "category_id": 1,
        "price": "350.00",
        "old_price": None,
        "stock": 5,
        "description": "Товар отключён администратором",
        "image_url": "https://example.test/media/product-103.jpg",
        "is_active": False,
    },
    {
        "id": 104,
        "name": "Пробник чая",
        "slug": "tea-sample",
        "category_id": 1,
        "price": "0.00",
        "old_price": None,
        "stock": 30,
        "description": "Бесплатный пробник",
        "image_url": "https://example.test/media/product-104.jpg",
        "is_active": True,
    },
    {
        "id": 105,
        "name": "Чашка фарфоровая",
        "slug": "porcelain-cup",
        "category_id": 2,
        "price": "700.00",
        "old_price": "900.00",
        "stock": 4,
        "description": "Фарфоровая чашка",
        "image_url": None,
        "is_active": True,
    },
    {
        "id": 106,
        "name": "Подарочный набор",
        "slug": "gift-set",
        "category_id": 3,
        "price": "2500.00",
        "old_price": "3000.00",
        "stock": 2,
        "description": "Товар находится в неактивной категории",
        "image_url": "https://example.test/media/product-106.jpg",
        "is_active": True,
    },
    {
        "id": 107,
        "name": "Чай улун молочный",
        "slug": "milk-oolong",
        "category_id": 1,
        "price": "700.50",
        "old_price": None,
        "stock": 3,
        "description": "",
        "image_url": "https://example.test/media/product-107.jpg",
        "is_active": True,
    },
]


@dataclass
class Category:
    id: int
    name: str
    is_active: bool


@dataclass
class Product:
    id: int
    name: str
    slug: str
    category_id: int
    category: Category
    price: Decimal
    old_price: Decimal | None
    stock: int
    description: str
    image_url: str
    is_active: bool

    def __post_init__(self):
        self._normalize()
        self._validate()

    def _normalize(self) -> None:
        self.price = Decimal(self.price)
        if self.old_price is not None:
            self.old_price = Decimal(self.old_price)

        if self.old_price and self.old_price < self.price:
            self.old_price = None

    def _validate(self) -> None:
        if not self.is_active:
            raise ValueError("Продукт должен быть активным.")

        if not self.category.is_active:
            raise ValueError("Категория продукта должна быть активной.")

        if not self.name:
            raise ValueError("Название продукта не может быть пустым.")

        if self.price <= 0:
            raise ValueError("Цена продукта должна быть больше нуля.")

        if not self.image_url:
            raise ValueError("URL изображения продукта не может быть пустым.")

        if not self.image_url.startswith(("http://", "https://")):
            raise ValueError("Не валидный URL изображения продукта.")


def filter_products(products: list[dict], categories: list[dict]) -> list[Product]:
    categories_map = {c["id"]: c for c in categories}
    result: list[Product] = []

    for product in products:
        try:
            category = Category(**categories_map[product["category_id"]])
            result.append(Product(**product, category=category))
        except ValueError as e:
            print(f"Ошибка валидации продукта {product.get('id')}: {e}")

    return result


def build_yml(
    products: list[dict], categories: list[dict], generated_at: datetime
) -> str:
    filtered_products = filter_products(products, categories)
    filtered_products.sort(key=lambda x: x.id)

    root = ET.Element("yml_catalog", date=generated_at.strftime("%Y-%m-%d %H:%M"))
    shop = ET.SubElement(root, "shop")

    ET.SubElement(shop, "name").text = "Test Shop"
    ET.SubElement(shop, "company").text = "Test Company"
    ET.SubElement(shop, "url").text = "https://example.test"

    currencies = ET.SubElement(shop, "currencies")
    ET.SubElement(currencies, "currency", id="RUB", rate="1")

    active_categories = {}
    for p in filtered_products:
        active_categories[p.category.id] = p.category

    categories_el = ET.SubElement(shop, "categories")
    for cat_id in sorted(active_categories):
        cat = active_categories[cat_id]
        ET.SubElement(categories_el, "category", id=str(cat.id)).text = cat.name

    offers = ET.SubElement(shop, "offers")

    for p in filtered_products:
        offer = ET.SubElement(
            offers,
            "offer",
            id=str(p.id),
            available="true" if p.stock > 0 else "false",
        )

        ET.SubElement(offer, "url").text = f"https://example.test/products/{p.slug}/"

        ET.SubElement(offer, "price").text = f"{p.price:.2f}"

        if p.old_price is not None and p.old_price > p.price:
            ET.SubElement(offer, "oldprice").text = f"{p.old_price:.2f}"

        ET.SubElement(offer, "currencyId").text = "RUB"
        ET.SubElement(offer, "categoryId").text = str(p.category_id)
        ET.SubElement(offer, "picture").text = p.image_url
        ET.SubElement(offer, "name").text = p.name

        if p.description:
            ET.SubElement(offer, "description").text = p.description

    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return xml_bytes.decode("utf-8")


class TestYandexYmlFeed(unittest.TestCase):
    def setUp(self) -> None:
        """Убрал принты во время тестов, чтоб не мешали"""
        self._stdout = sys.stdout
        sys.stdout = None

        self.generated_at = datetime(2026, 6, 18, 12, 0)

    def tearDown(self) -> None:
        sys.stdout = self._stdout

    def parse_xml(self, xml: str) -> ET.Element:
        return ET.fromstring(xml)

    def build(self):
        return build_yml(
            products=PRODUCTS,
            categories=CATEGORIES,
            generated_at=self.generated_at,
        )

    def test_generated_xml_is_valid(self) -> None:
        result_xml = self.build()
        root = self.parse_xml(result_xml)
        self.assertEqual(root.tag, "yml_catalog")

    def test_only_valid_products_are_in_feed(self) -> None:
        result_xml = self.build()
        root = self.parse_xml(result_xml)

        offer_ids = {offer.get("id") for offer in root.findall(".//offer")}

        self.assertIn("101", offer_ids)
        self.assertIn("102", offer_ids)
        self.assertIn("107", offer_ids)

        self.assertNotIn("103", offer_ids)
        self.assertNotIn("104", offer_ids)
        self.assertNotIn("105", offer_ids)
        self.assertNotIn("106", offer_ids)

    def test_available_flag_is_correct(self) -> None:
        result_xml = self.build()
        root = self.parse_xml(result_xml)

        offers = {offer.get("id"): offer for offer in root.findall(".//offer")}

        self.assertEqual(offers["101"].get("available"), "true")
        self.assertEqual(offers["102"].get("available"), "false")
        self.assertEqual(offers["107"].get("available"), "true")

    def test_price_format_is_correct(self) -> None:
        result_xml = self.build()
        root = self.parse_xml(result_xml)

        prices = {
            offer.get("id"): offer.findtext("price")
            for offer in root.findall(".//offer")
        }

        self.assertEqual(prices["101"], "490.00")
        self.assertEqual(prices["102"], "1500.00")
        self.assertEqual(prices["107"], "700.50")

    def test_old_price_rules(self) -> None:
        result_xml = self.build()
        root = self.parse_xml(result_xml)

        offers = {offer.get("id"): offer for offer in root.findall(".//offer")}

        self.assertIsNotNone(offers["101"].find("oldprice"))
        self.assertEqual(offers["101"].findtext("oldprice"), "590.00")

        self.assertIsNone(offers["102"].find("oldprice"))
        self.assertIsNone(offers["107"].find("oldprice"))

    def test_xml_parses_without_errors(self) -> None:
        result_xml = self.build()

        try:
            self.parse_xml(result_xml)
        except ET.ParseError as e:
            self.fail(f"XML is invalid: {e}")


if __name__ == "__main__":
    result = build_yml(
        products=PRODUCTS,
        categories=CATEGORIES,
        generated_at=datetime(2026, 6, 18, 12, 0),
    )

    print("\n", result, "\n")
    print("Тесты:")
    unittest.main()


# Теоретическая вьюха
"""
class YandexYmlFeedService:
    def __init__(
        self, 
        products_repo: ProductsRepository, 
        categories_repo: CategoriesRepository, 
        generated_at: datetime
    ) -> None:
       self.products_repo = products_repo
       self.categories_repo = categories_repo
       self.generated_at = generated_at

    def build_yml(self) -> str:
        ...


def get_yml_feed_service() -> YandexYmlFeedService:
    ...


class YandexYmlFeedView(View):
    def get(self, request, *args, **kwargs) -> HttpResponse:
        service = get_yml_feed_service()
        yml_content = service.build_yml()

        response = HttpResponse(yml_content, content_type="application/xml; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="yandex_feed.xml"'

        return response
"""

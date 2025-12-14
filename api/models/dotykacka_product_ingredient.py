from django.db import models
from api.models.dotykacka_products import DotykackaProduct

class DotykackaProductIngredient(models.Model):
    UNIT_CHOICES = [
        ('Piece', 'Piece'),
        ('Litre', 'Litre'),
        ('Gram', 'Gram'),
        ('Kilogram', 'Kilogram'),
        ('Millilitre', 'Millilitre'),
        ('Pack', 'Pack'),
        # Thêm các đơn vị khác nếu cần
    ]

    cloud_id = models.BigIntegerField(verbose_name="Cloud ID")
    parent_product = models.ForeignKey(DotykackaProduct, on_delete=models.CASCADE, verbose_name="Parent Product", related_name="ingredients_parent_product")
    product = models.ForeignKey(DotykackaProduct, on_delete=models.CASCADE, verbose_name="Product (Ingredient)", related_name="ingredients_product")
    deleted = models.BooleanField(default=False, verbose_name="Is Deleted")
    quantity = models.FloatField(verbose_name="Quantity")
    unit = models.CharField(max_length=32, choices=UNIT_CHOICES, verbose_name="Unit")
    version_date = models.DateTimeField(verbose_name="Version Date")

    product_ingredient_id = models.BigIntegerField(unique=True, verbose_name="Dotykacka Relationship ID")  # 'id' field từ API

    class Meta:
        verbose_name = "Product Ingredient"
        verbose_name_plural = "Product Ingredients"
        unique_together = ('cloud_id', 'parent_product', 'product')

    def __str__(self):
        return f"Ingredient {self.product} for Product {self.parent_product}"

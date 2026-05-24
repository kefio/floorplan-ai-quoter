from django.db import models
from decimal import Decimal

class Project(models.Model):
    project_name = models.CharField(max_length=255)
    client_name = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    florplan_original_image = models.BinaryField(null=True, blank=True)
    florplan_processed_image = models.BinaryField(null=True, blank=True)
    concept = models.TextField(null=True, blank=True)
    elements = models.TextField(null=True, blank=True)
    grouped_predictions_json = models.TextField(null=True, blank=True)
    quotation = models.TextField(null=True, blank=True)
    total_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True,
        default=Decimal('0.00')
    )

class Product(models.Model):
    name = models.CharField(max_length=255, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True,
        default=Decimal('0.00')
    )
    image = models.BinaryField(null=True, blank=True)
    code_production = models.CharField(max_length=50, null=True, blank=True)
    meproject_code = models.CharField(max_length=50, null=True, blank=True)
    product_name = models.CharField(max_length=50, null=True, blank=True)
    item = models.CharField(max_length=50, null=True, blank=True)
    version = models.CharField(max_length=50, null=True, blank=True)
    box_depth = models.IntegerField(null=True, blank=True)
    box_height = models.IntegerField(null=True, blank=True)
    box_width = models.IntegerField(null=True, blank=True)
    cbm = models.FloatField(null=True, blank=True)
    qty_20 = models.IntegerField(null=True, blank=True)
    qty_40hq = models.IntegerField(null=True, blank=True)
    pcs_carton = models.IntegerField(null=True, blank=True)



from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import MinValueValidator

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        COLLECTOR = "COLLECTOR", "Collector"
        RETAILER = "RETAILER", "Retailer"

    phone = models.CharField(max_length=20, blank=True)
    profile_picture = models.ImageField(upload_to="profile_pictures/", blank=True, null=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.COLLECTOR)
    is_verified = models.BooleanField(default=False)
    hashed_otp = models.CharField(max_length=128, blank=True, null=True)
    otp_expires_at = models.DateTimeField(blank=True, null=True)
    reset_hash = models.CharField(max_length=128, blank=True, null=True)
    reset_expires_at = models.DateTimeField(blank=True, null=True)
    
    def save(self, *args, **kwargs):
        if self.is_staff or self.is_superuser:
            self.role = self.Role.ADMIN

        super().save(*args, **kwargs)

    def __str__(self):
        return self.username

class HerbCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Herb(models.Model):
    class Unit(models.TextChoices):
        KG = "KG", "Kilogram"
        GRAM = "GRAM", "Gram"
        LITRE = "LITRE", "Litre"
        PIECE = "PIECE", "Piece"

    category = models.ForeignKey(HerbCategory, on_delete=models.PROTECT, related_name="herbs")
    name = models.CharField(max_length=150)
    scientific_name = models.CharField(max_length=200, blank=True)
    local_name = models.CharField(max_length=150, blank=True)
    description = models.TextField(blank=True)
    default_unit = models.CharField(max_length=10, choices=Unit.choices, default=Unit.KG)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["category", "name"],
                name="unique_herb_per_category"
            )
        ]

    def __str__(self):
        return self.name

class CollectionBatch(models.Model):
    class QualityGrade(models.TextChoices):
        EXCELLENT = "EXCELLENT", "Excellent"
        GOOD = "GOOD", "Good"
        AVERAGE = "AVERAGE", "Average"
        POOR = "POOR", "Poor"
        UNGRADED = "UNGRADED", "Ungraded"

    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        PARTIALLY_SOLD = "PARTIALLY_SOLD", "Partially Sold"
        SOLD = "SOLD", "Sold"
        INACTIVE = "INACTIVE", "Inactive"

    class Unit(models.TextChoices):
        KG = "KG", "Kilogram"
        GRAM = "GRAM", "Gram"
        LITRE = "LITRE", "Litre"
        PIECE = "PIECE", "Piece"

    collector = models.ForeignKey(User, on_delete=models.PROTECT, related_name="collection_batches")
    herb = models.ForeignKey(Herb, on_delete=models.PROTECT, related_name="collection_batches")
    quantity = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    available_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    unit = models.CharField(max_length=10, choices=Unit.choices)
    collection_date = models.DateField()
    collection_location = models.CharField(max_length=200)
    quality_grade = models.CharField(max_length=15, choices=QualityGrade.choices, default=QualityGrade.UNGRADED)
    asking_price = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.herb.name} - {self.collector.username}"

class Store(models.Model):
    owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name="stores")
    store_name = models.CharField(max_length=150)
    address = models.CharField(max_length=250)
    phone = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.store_name

class Purchase(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACCEPTED = "ACCEPTED", "Accepted"
        COMPLETED = "COMPLETED", "Completed"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    collector = models.ForeignKey(User, on_delete=models.PROTECT, related_name="purchases_as_collector")
    retailer = models.ForeignKey(User, on_delete=models.PROTECT, related_name="purchases_as_retailer")
    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="purchases")
    purchase_date = models.DateField(auto_now_add=True)
    total_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Purchase #{self.id} - {self.collector.username}"

class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name="items")
    collection_batch = models.ForeignKey(CollectionBatch, on_delete=models.PROTECT, related_name="purchase_items")
    quantity = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])

    @property
    def subtotal(self):
        return self.quantity * self.unit_price

    def __str__(self):
        return f"{self.collection_batch.herb.name} - Purchase #{self.purchase_id}"

class InventoryBatch(models.Model):
    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="inventory_batches")
    herb = models.ForeignKey(Herb, on_delete=models.PROTECT, related_name="inventory_batches")
    purchase_item = models.OneToOneField(PurchaseItem, on_delete=models.PROTECT, related_name="inventory_batch")
    quantity_received = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    quantity_available = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    unit = models.CharField(max_length=10, choices=Herb.Unit.choices)
    received_date = models.DateField()
    expiry_date = models.DateField(null=True, blank=True)
    quality_grade = models.CharField(
        max_length=15,
        choices=CollectionBatch.QualityGrade.choices,
        default=CollectionBatch.QualityGrade.UNGRADED
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.herb.name} - {self.store.store_name}"

class Sale(models.Model):
    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="sales")
    sold_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="sales")
    customer_name = models.CharField(max_length=150, blank=True)
    customer_phone = models.CharField(max_length=20, blank=True)
    sale_date = models.DateTimeField(auto_now_add=True)
    total_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0, validators=[MinValueValidator(0)])

    def __str__(self):
        return f"Sale #{self.id} - {self.store.store_name}"

class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="items")
    inventory_batch = models.ForeignKey(InventoryBatch, on_delete=models.PROTECT, related_name="sale_items")
    quantity = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])

    @property
    def subtotal(self):
        return self.quantity * self.unit_price

    def __str__(self):
        return f"{self.inventory_batch.herb.name} - Sale #{self.sale_id}"

class StockMovement(models.Model):
    class MovementType(models.TextChoices):
        IN = "IN", "Stock In"
        OUT = "OUT", "Stock Out"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"
        WASTE = "WASTE", "Waste"

    inventory_batch = models.ForeignKey(InventoryBatch, on_delete=models.PROTECT, related_name="stock_movements")
    movement_type = models.CharField(max_length=15, choices=MovementType.choices)
    quantity = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    note = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="stock_movements")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.inventory_batch.herb.name} - {self.movement_type}"

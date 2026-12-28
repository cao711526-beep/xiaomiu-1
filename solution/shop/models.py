from django.db import models
class Author(models.Model):
    name=models.CharField(max_length=120); country=models.CharField(max_length=2)
class Book(models.Model):
    author=models.ForeignKey(Author,on_delete=models.CASCADE,related_name="books")
    title=models.CharField(max_length=200); price=models.DecimalField(max_digits=8,decimal_places=2)
    published_year=models.IntegerField()
class Customer(models.Model):
    name=models.CharField(max_length=120); email=models.EmailField(unique=True); country=models.CharField(max_length=2)
class Order(models.Model):
    customer=models.ForeignKey(Customer,on_delete=models.CASCADE,related_name="orders")
    status=models.CharField(max_length=20)
    created_at=models.DateTimeField()
    class Meta:
        indexes=[models.Index(fields=["status","-created_at"],name="order_status_created_idx"),
                 models.Index(fields=["-created_at"],name="order_created_idx")]
class OrderItem(models.Model):
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name="items")
    book=models.ForeignKey(Book,on_delete=models.CASCADE,related_name="order_items")
    quantity=models.PositiveIntegerField(); unit_price=models.DecimalField(max_digits=8,decimal_places=2)
    class Meta:
        indexes=[models.Index(fields=["order","book"],name="item_order_book_idx")]

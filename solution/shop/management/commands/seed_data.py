import random
from datetime import timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from shop.models import Author,Book,Customer,Order,OrderItem
class Command(BaseCommand):
    help="Seed deterministic demo data (idempotent: clears shop tables first)."
    def add_arguments(self,p):
        p.add_argument("--orders",type=int,default=6000)
    @transaction.atomic
    def handle(self,*a,**o):
        rng=random.Random(12842)
        OrderItem.objects.all().delete();Order.objects.all().delete()
        Book.objects.all().delete();Customer.objects.all().delete();Author.objects.all().delete()
        authors=Author.objects.bulk_create([Author(name=f"Author {i:02d}",country=rng.choice(["CN","US","GB","JP","FR"])) for i in range(40)])
        books=[]
        for i in range(400):
            books.append(Book(author=authors[i%40],title=f"Book {i:03d}",
                price=Decimal(rng.randrange(500,12000))/100,published_year=rng.randrange(1990,2027)))
        books=Book.objects.bulk_create(books)
        customers=Customer.objects.bulk_create([Customer(name=f"Customer {i:03d}",email=f"c{i}@example.com",country=rng.choice(["CN","US","GB","JP"])) for i in range(300)])
        now=timezone.now(); statuses=["paid","shipped","pending","cancelled"]
        orders=[]
        for i in range(o["orders"]):
            orders.append(Order(customer=rng.choice(customers),status=rng.choices(statuses,weights=[55,25,15,5])[0],
                created_at=now-timedelta(days=rng.randrange(0,365),hours=rng.randrange(0,24))))
        orders=Order.objects.bulk_create(orders)
        items=[]
        for order in orders:
            for book in rng.sample(books,rng.randrange(1,5)):
                items.append(OrderItem(order=order,book=book,quantity=rng.randrange(1,4),unit_price=book.price))
        OrderItem.objects.bulk_create(items,batch_size=2000)
        self.stdout.write(f"seeded authors={len(authors)} books={len(books)} customers={len(customers)} orders={len(orders)} items={len(items)}")

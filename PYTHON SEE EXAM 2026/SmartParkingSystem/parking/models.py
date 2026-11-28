from django.db import models


class ParkingSlot(models.Model):
    SLOT_TYPES = [
        ('Car', 'Car'),
        ('Bike', 'Bike'),
    ]

    STATUS_CHOICES = [
        ('Free', 'Free'),
        ('Occupied', 'Occupied'),
    ]

    slot_number = models.CharField(max_length=10, unique=True)
    slot_type = models.CharField(max_length=10, choices=SLOT_TYPES)
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='Free'
    )

    def __str__(self):
        return self.slot_number


class Vehicle(models.Model):
    vehicle_number = models.CharField(max_length=20, unique=True)
    vehicle_type = models.CharField(max_length=10)
    parking_slot = models.ForeignKey(
        ParkingSlot,
        on_delete=models.CASCADE
    )
    entry_time = models.DateTimeField()
    exit_time = models.DateTimeField(null=True, blank=True)
    parking_charge = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=0
    )

    def __str__(self):
        return self.vehicle_number
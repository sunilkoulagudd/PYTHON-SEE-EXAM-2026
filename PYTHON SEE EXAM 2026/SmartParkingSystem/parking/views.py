import time
from datetime import datetime
from math import ceil

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone

from .models import ParkingSlot, Vehicle
# CHECK ATTENDANT ACCESS
def is_attendant(user):
    return user.is_authenticated and not user.is_superuser


# CHECK MANAGER ACCESS
def is_manager(user):
    return user.is_authenticated and user.is_superuser



# LOGIN PAGE
def login_view(request):

    if request.method == "POST":

        failed_attempts = request.session.get("failed_attempts", 0)
        lockout_time = request.session.get("lockout_time", 0)

        # CHECK LOGIN LOCK
        if time.time() < lockout_time:

            remaining = int(lockout_time - time.time())

            messages.error(
                request,
                f"Login blocked! Try again in {remaining} seconds."
            )

            return render(request, "parking/login.html")

        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            # RESET FAILED ATTEMPTS
            request.session["failed_attempts"] = 0
            request.session["lockout_time"] = 0

            login(request, user)

            if user.is_superuser:
                return redirect("manager_dashboard")

            return redirect("attendant_dashboard")

        else:

            failed_attempts += 1

            request.session["failed_attempts"] = failed_attempts

            if failed_attempts >= 3:

                request.session["lockout_time"] = time.time() + 900
                request.session["failed_attempts"] = 0

                messages.error(
                    request,
                    "Too many failed attempts! Login blocked for 15 minutes."
                )

            else:

                messages.error(
                    request,
                    f"Invalid username or password! Attempt {failed_attempts} of 3."
                )

    return render(request, "parking/login.html")


# ATTENDANT DASHBOARD
@user_passes_test(is_attendant)
def attendant_dashboard(request):
    total_slots = ParkingSlot.objects.count()

    free_slots = ParkingSlot.objects.filter(
        status="Free"
    ).count()

    occupied_slots = ParkingSlot.objects.filter(
        status="Occupied"
    ).count()

    slots = ParkingSlot.objects.all().order_by("slot_number")

    context = {
        "total_slots": total_slots,
        "free_slots": free_slots,
        "occupied_slots": occupied_slots,
        "slots": slots,
    }

    return render(
        request,
        "parking/attendant_dashboard.html",
        context
    )


# MANAGER DASHBOARD
@user_passes_test(is_manager)
def manager_dashboard(request):

    parked_vehicles = Vehicle.objects.filter(
        exit_time__isnull=True
    ).select_related("parking_slot")

    return render(
        request,
        "parking/manager_dashboard.html",
        {"parked_vehicles": parked_vehicles}
    )


# LOGOUT
@login_required
def logout_view(request):

    logout(request)

    return redirect("login")


# VEHICLE ENTRY
@user_passes_test(is_attendant)
def vehicle_entry(request):

    if request.method == "POST":

        vehicle_number = request.POST.get(
            "vehicle_number", ""
        ).strip().upper()

        vehicle_type = request.POST.get("vehicle_type")

        if not vehicle_number:

            messages.error(
                request,
                "Please enter vehicle number!"
            )

        elif vehicle_type not in ["Car", "Bike"]:

            messages.error(
                request,
                "Please select a valid vehicle type!"
            )

        else:

            already_parked = Vehicle.objects.filter(
                vehicle_number=vehicle_number,
                exit_time__isnull=True
            ).exists()

            if already_parked:

                messages.error(
                    request,
                    "This vehicle is already parked!"
                )

            else:

                slot = ParkingSlot.objects.filter(
                    slot_type=vehicle_type,
                    status="Free"
                ).first()

                if slot:

                    Vehicle.objects.create(
                        vehicle_number=vehicle_number,
                        vehicle_type=vehicle_type,
                        parking_slot=slot,
                        entry_time=timezone.now()
                    )

                    slot.status = "Occupied"
                    slot.save()

                    messages.success(
                        request,
                        f"Vehicle parked successfully in slot {slot.slot_number}!"
                    )

                else:

                    messages.error(
                        request,
                        "No parking slots available!"
                    )

    return redirect("attendant_dashboard")


# VEHICLE EXIT
@user_passes_test(is_attendant)
def vehicle_exit(request):
    

    if request.method == "POST":

        vehicle_number = request.POST.get(
            "vehicle_number", ""
        ).strip().upper()

        exit_time_input = request.POST.get("exit_time")

        if not vehicle_number or not exit_time_input:

            messages.error(
                request,
                "Please enter vehicle number and exit time!"
            )

            return redirect("attendant_dashboard")

        vehicle = Vehicle.objects.filter(
            vehicle_number=vehicle_number,
            exit_time__isnull=True
        ).first()

        if vehicle is None:

            messages.error(
                request,
                "Vehicle not found or already exited!"
            )

            return redirect("attendant_dashboard")

        try:

            exit_time = datetime.fromisoformat(exit_time_input)

            if timezone.is_naive(exit_time):
                exit_time = timezone.make_aware(exit_time)

            if exit_time <= vehicle.entry_time:

                messages.error(
                    request,
                    "Exit time must be after entry time!"
                )

                return redirect("attendant_dashboard")

            duration = exit_time - vehicle.entry_time

            hours = max(
                1,
                ceil(duration.total_seconds() / 3600)
            )

            if hours == 1:
                charge = 20
            else:
                charge = min(
                    20 + (hours - 1) * 10,
                    100
                )

            vehicle.exit_time = exit_time
            vehicle.parking_charge = charge
            vehicle.save()

            slot = vehicle.parking_slot
            slot.status = "Free"
            slot.save()

            messages.success(
                request,
                f"Vehicle exited successfully! Parking charge: Rs. {charge}"
            )

        except ValueError:

            messages.error(
                request,
                "Invalid exit date or time!"
            )

    return redirect("attendant_dashboard")
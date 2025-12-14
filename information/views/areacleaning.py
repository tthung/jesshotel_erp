from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.timezone import now
from accounts.logging_utils import log_event
from information.models import AreaClean, RoomClean
from calendarapp.models import LocationPoint

@login_required
def area_clean(request):
    area_clean = AreaClean.objects.all()
    location_point = LocationPoint.objects.all()

    return render(request, 'information/area_clean.html', {
        'area_clean': area_clean,
        'location_point': location_point,
        'parent': 'pages',
        'segment': 'area_clean',
    })

@login_required
def add_area_clean(request):
    if request.method == "POST":
        name = request.POST.get('name', '').strip()
        address = request.POST.get('address', '').strip()
        location_point_id = request.POST.get('location_point')
        active = request.POST.get('active', False) == 'on'

        if not name:
            messages.error(request, 'Error: Area name is required!')
            return redirect('information:area_clean')

        try:
            location_point = LocationPoint.objects.get(id=location_point_id)
            area_clean = AreaClean.objects.create(
                name=name,
                address=address,
                location_point=location_point,
                is_active=active,
                created_by=request.user,
                updated_by=request.user,
                created_at=now(),
                updated_at=now()
            )

            log_event(request.user, 'Add Area Clean', area_clean, request=request)
            messages.success(request, 'Area clean added successfully!')

        except AreaClean.DoesNotExist:
            messages.error(request, 'Error: Area clean not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

        return redirect('information:area_clean')

    return redirect('information:area_clean')

@login_required
def edit_area_clean(request):
    if request.method == "POST":
        id = request.POST.get('area_clean_id')
        name = request.POST.get('name')
        location_point_id = request.POST.get('location_point')
        address = request.POST.get('address')
        active = request.POST.get('active', False) == 'on'

        try:
            location_point = LocationPoint.objects.get(id=location_point_id)
            area_clean = AreaClean.objects.get(id=id)

            area_clean.name = name
            area_clean.address = address
            area_clean.location_point = location_point
            area_clean.is_active = active
            area_clean.updated_by = request.user
            area_clean.updated_at = now()
            area_clean.save()

            log_event(request.user, 'Edit Area Clean', area_clean, request=request)
            messages.success(request, 'Area clean updated successfully!')

        except AreaClean.DoesNotExist:
            messages.error(request, 'Error: Area clean not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

    return redirect('information:area_clean')

@login_required
def room_clean(request):
    room_clean = RoomClean.objects.all()
    area_clean = AreaClean.objects.all()
    location_point = LocationPoint.objects.all()

    return render(request, 'information/room_clean.html', {
        'room_clean': room_clean,
        'area_clean': area_clean,
        'location_point': location_point,
        'parent': 'pages',
        'segment': 'room_clean',
    })

@login_required
def add_room_clean(request):
    if request.method == "POST":
        room = request.POST.get('room')
        location_id = request.POST.get('location')
        location_point_id = request.POST.get('location_point')
        is_active = request.POST.get('active', False) == 'on'
        time_clean_checkout = request.POST.get('time_clean_checkout')
        time_clean_stay = request.POST.get('time_clean_stay')
        
        if not room:
            messages.error(request, 'Error: Room name is required!')
            return redirect('information:room_clean')
        
        try:
            location = AreaClean.objects.get(id=location_id)
            location_point = LocationPoint.objects.get(id=location_point_id)
            room_clean = RoomClean.objects.create(
                room=room,
                location=location,
                location_point=location_point,
                is_active=is_active,
                time_clean_checkout=time_clean_checkout,
                time_clean_stay=time_clean_stay,
                created_by=request.user,
                updated_by=request.user,
                created_at=now(),
                updated_at=now()
            )

            log_event(request.user, 'Add Room Clean', room_clean, request=request)
            messages.success(request, 'Room clean added successfully!')
            
        except RoomClean.DoesNotExist:
            messages.error(request, 'Error: Room clean not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

        return redirect('information:room_clean')

    return redirect('information:room_clean')

@login_required
def edit_room_clean(request):
    if request.method == "POST":
        id = request.POST.get('room_clean_id')
        room = request.POST.get('room')
        location_id = request.POST.get('location')
        location_point_id = request.POST.get('location_point')
        active = request.POST.get('active', False) == 'on'
        time_clean_checkout = request.POST.get('time_clean_checkout')
        time_clean_stay = request.POST.get('time_clean_stay')

        try:
            location = AreaClean.objects.get(id=location_id)
            location_point = LocationPoint.objects.get(id=location_point_id)
            
            room_clean = RoomClean.objects.get(id=id)

            room_clean.room = room
            room_clean.location = location
            room_clean.location_point = location_point
            room_clean.is_active = active
            room_clean.time_clean_checkout = time_clean_checkout
            room_clean.time_clean_stay = time_clean_stay
            room_clean.updated_by = request.user
            room_clean.updated_at = now()
            room_clean.save()

            log_event(request.user, 'Edit Room Clean', room_clean, request=request)
            messages.success(request, 'Room clean updated successfully!')
            
        except RoomClean.DoesNotExist:
            messages.error(request, 'Error: Room clean not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

        return redirect('information:room_clean')

    return redirect('information:room_clean')
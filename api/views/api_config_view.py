from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.utils.timezone import now
from django.contrib import messages
from api.models import VendorConfig, APIConfig
from accounts.logging_utils import log_event
    
@login_required
def api_config_list(request):
    api_configs = APIConfig.objects.all().order_by('name')
    vendor_configs = VendorConfig.objects.all().order_by('vendor')

    # xử lý full_url trong Python
    api_data = []
    for api in api_configs:
        endpoint = api.endpoint or ''
        if not endpoint.startswith('/'):
            endpoint = '/erp/' + endpoint
        full_url = f"{request.scheme}://{request.get_host()}{endpoint}"
        api_data.append({
            'object': api,
            'full_url': full_url,
        })

    return render(request, 'api/api_config_list.html', {
        'api_data': api_data,
        'vendor_configs': vendor_configs,
        'request': request,
        "parent": "pages",
        "segment": "api_config_list",
    })
    
@login_required
def add_api_config(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        vendor = request.POST.get('vendor')
        endpoint = request.POST.get('endpoint')
        description = request.POST.get('description')
        active = request.POST.get('active', False) == 'on'

        if not name:
            messages.error(request, 'Error: API Config name is required!')
            return redirect('api:api_config_list')
        
        if not vendor:
            messages.error(request, 'Error: Vendor is required!')
            return redirect('api:api_config_list')
        
        try:
            vendor_config = VendorConfig.objects.get(id=vendor)
            
            api_config = APIConfig.objects.create(
                name=name,
                vendor=vendor_config,
                endpoint=endpoint,
                description=description,
                active=active,
                created_by=request.user,
                updated_by=request.user
            )
            
            log_event(request.user, 'Add API Config', api_config, request=request)
            messages.success(request, 'API Config added successfully!')
            
        except APIConfig.DoesNotExist:
            messages.error(request, 'Error: API Config not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
            
        return redirect('api:api_config_view')
    
    return redirect('api:api_config_view')

@login_required
def edit_api_config(request):
    if request.method == 'POST':
        api_config_id = request.POST.get('api_config_id')
        name = request.POST.get('name')
        vendor = request.POST.get('vendor')
        endpoint = request.POST.get('endpoint')
        description = request.POST.get('description')
        active = request.POST.get('active', False) == 'on'

        try:
            vendor_config = VendorConfig.objects.get(id=vendor)
            api_config = APIConfig.objects.get(id=api_config_id)
            
            api_config.name = name
            api_config.vendor = vendor_config
            api_config.endpoint = endpoint
            api_config.description = description
            api_config.active = active
            api_config.updated_by = request.user
            api_config.save()
            
            log_event(request.user, 'Edit API Config', api_config, request=request)
            messages.success(request, 'API Config updated successfully!')
            
        except APIConfig.DoesNotExist:
            messages.error(request, 'Error: API Config not found!')
            
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
        
    return redirect('api:api_config_view')
 
from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from ssoegw.models import Infolog
from ssoegw.forms import InfologForm, InfologLinkFileUploadForm
from ssoegw.views import create_infolog_on_egroupware, edit_infolog_on_egroupware, upload_file_to_infolog_on_egroupware  # Hàm gửi dữ liệu lên EGroupware (cần triển khai)
from accounts.logging_utils import log_event
    
@login_required
def add_infolog_register(request):
    if request.method == 'POST':
        form = InfologForm(request.POST)
        if form.is_valid():
            infolog = form.save(commit=False)
            try:
                response = create_infolog_on_egroupware(infolog)
                log_event(request.user, 'Add Infolog', form.instance, request=request)
                return JsonResponse({'success': True})
            except Exception as e:
                return JsonResponse({'success': False, 'error': f'Failed to sync with EGroupware: {str(e)}'})
        else:
            return JsonResponse({'success': False, 'error': 'Invalid form data.'})
    return JsonResponse({'success': False, 'error': 'Invalid request method.'})

@login_required
def edit_infolog_register(request, infolog_id):
    infolog_register = get_object_or_404(Infolog, infolog_id=infolog_id)  # Sử dụng infolog_id thay vì uid
    if request.method == 'POST':
        form = InfologForm(request.POST, instance=infolog_register)
        if form.is_valid():
            infolog = form.save(commit=False)
            try:
                response = edit_infolog_on_egroupware(infolog_id, infolog)
                log_event(request.user, 'Edit Infolog', form.instance, request=request)
                return JsonResponse({'success': True})
            except Exception as e:
                return JsonResponse({'success': False, 'error': f'Failed to sync with EGroupware: {str(e)}'})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = InfologForm(instance=infolog_register)
        return JsonResponse({'form': form.as_p()})


@login_required 
def get_infolog_info(request, pk): 
    infolog = get_object_or_404(Infolog, pk=pk)
    data = {
        "title": infolog.title,
        "description": infolog.description,
        "participants": [p.id for p in infolog.participants.all()],
        "start": infolog.start.strftime("%Y-%m-%dT%H:%M:%S"),
        "due": infolog.due.strftime("%Y-%m-%dT%H:%M:%S"),
        "priority": infolog.priority,
        "status": infolog.status,
        "privacy": infolog.privacy,
        "infolog_type": infolog.infolog_type,
        "time_zone": infolog.time_zone
    } 
    return JsonResponse(data)

@login_required
def create_infolog_link(request):
    """
    Tạo link hoặc upload file lên EGroupware cho Infolog.
    """
    if request.method == 'POST':
        form = InfologLinkFileUploadForm(request.POST, request.FILES)
        if form.is_valid():
            infolog = form.cleaned_data['infolog']  # Infolog đã chọn
            file = form.cleaned_data['file']  # File được tải lên
            filename = file.name  # Lấy tên file

            try:
                print(f"Uploading file {filename} to Infolog ID {infolog.infolog_id}")
                print(f"File content: {file}")
                # Tạo link hoặc upload file qua API
                response = upload_file_to_infolog_on_egroupware(request, infolog.infolog_id, file, filename)
                print(f"Response content: {response}")

                if response['success']:  # Check the 'success' key in the response dictionary
                    # Log the full response content for debugging
                    log_event(request.user, 'Upload File to Infolog', response.get('location', ''), request=request)
                    return JsonResponse({
                        'success': True,
                        'message': "File uploaded successfully.",
                        'location': response.get('location', '')
                    })
                else:
                    return JsonResponse({
                        'success': False,
                        'error': response.get('message', 'Unknown error occurred.')
                    })
            except Exception as e:
                return JsonResponse({'success': False, 'error': f"An error occurred: {str(e)}"})
        else:
            return JsonResponse({
                'success': False,
                'error': 'Invalid form data.',
                'form_errors': form.errors.as_json(),
            })

    return JsonResponse({'success': False, 'error': 'Invalid request method.'})
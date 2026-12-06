from django.http import JsonResponse


def api_root(request, version='v1'):
    return JsonResponse({'service': 'Gantavya360 API', 'version': version, 'status': 'available'})


def health(request, version='v1'):
    return JsonResponse({'status': 'ok', 'service': 'ganttavya360-api'})

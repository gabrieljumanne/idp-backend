from rest_framework.views import exception_handler
from rest_framework import status
#from rest_framework.response import Response


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        error_detail = response.data
        
        if isinstance(error_detail, list) and len(error_detail) == 1:
            error_detail = error_detail[0]
            
        response.data = {
            'success': False,
            'error': {
                'status_code': response.status_code,
                'detail': error_detail,
            }
        }
    return response

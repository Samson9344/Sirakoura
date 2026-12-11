from django.db import connection
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET


@require_GET
def home(request):
    # Le calendrier et le catalogue publics arrivent au lot C ; l'accueil respecte déjà
    # la hiérarchie imposée : le calendrier en premier, puis les opportunités.
    return render(request, "core/home.html")


@require_GET
@never_cache
def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return JsonResponse({"status": "ok"})

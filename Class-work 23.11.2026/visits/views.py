from django.shortcuts import render

VISIT_COOKIE_NAME = "site_visits"

def home(request):
    raw_count = request.COOKIES.get(VISIT_COOKIE_NAME)
    if raw_count is None:
        message = "Вітаємо! Це ваш перший візит"
        previous_visits = 0
        new_count = 1
    else:
        try:
            previous_visits = max(0, int(raw_count))
        except (TypeError, ValueError):
            previous_visits = 0
        message = f"Вітаємо знову! Кількість ваших попередніх відвідувань: {previous_visits}"
        new_count = previous_visits + 1
    response = render(request, "visits/home.html", {
        "message": message, "previous_visits": previous_visits
    })
    response.set_cookie(VISIT_COOKIE_NAME, str(new_count), max_age=60*60*24*365, httponly=True, samesite="Lax")
    return response

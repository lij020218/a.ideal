from django.shortcuts import render
import requests

def home(request):
    query = request.GET.get("q")  # 검색어 입력값 받기
    results = []

    if query:
        # 로컬 API 호출 (recommend 엔드포인트 사용)
        url = "http://127.0.0.1:8000/api/recommend/"
        response = requests.get(url, params={"q": query})
        
        if response.status_code == 200:
            data = response.json()
            results = data.get("results", [])

    return render(request, "home.html", {"results": results, "query": query})

def prompt_page(request):
    return render(request, "prompt.html")


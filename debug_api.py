
import requests
import json

url = 'https://app.rakuten.co.jp/services/api/BooksBook/Search/20170404'
params = {
    'applicationId': '1026204440847323549',
    'title': 'Python',
    'hits': 1,
    'sort': 'standard'
}

try:
    response = requests.get(url, params=params)
    data = response.json()
    print(json.dumps(data, indent=2, ensure_ascii=False))
except Exception as e:
    print(e)

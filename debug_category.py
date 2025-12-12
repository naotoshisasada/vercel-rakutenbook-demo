import requests
import json

url = 'https://app.rakuten.co.jp/services/api/BooksBook/Search/20170404'

# Test with nonfiction category
params = {
    'applicationId': '1026204440847323549',
    'title': 'Python',
    'booksGenreId': '002',  # ノンフィクション・教養
    'hits': 5,
    'sort': 'standard'
}

print("Testing with nonfiction category (booksGenreId=002):")
print(f"Params: {params}\n")

try:
    response = requests.get(url, params=params)
    data = response.json()
    print(f"Status Code: {response.status_code}")
    print(f"Count: {data.get('count', 0)}")
    print(f"Items returned: {len(data.get('Items', []))}")
    
    if len(data.get('Items', [])) > 0:
        print("\nFirst item:")
        print(json.dumps(data['Items'][0], indent=2, ensure_ascii=False))
    else:
        print("\nNo items found!")
        print(f"Full response: {json.dumps(data, indent=2, ensure_ascii=False)}")
except Exception as e:
    print(f"Error: {e}")

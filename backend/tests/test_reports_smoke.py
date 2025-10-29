import requests

# Simple smoke test - run after server is started
BASE = "http://localhost:8000/api/reports/"

def test_list():
    r = requests.get(BASE)
    assert r.status_code == 200

if __name__ == '__main__':
    print('Listing reports...')
    r = requests.get(BASE)
    print(r.status_code, r.text)

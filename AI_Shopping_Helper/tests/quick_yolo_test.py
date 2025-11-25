import requests
from PIL import Image
from io import BytesIO

img = Image.new('RGB', (600, 600), color='blue')
buf = BytesIO()
img.save(buf, format='JPEG')
buf.seek(0)

r = requests.post('http://127.0.0.1:5000/api/visual/detect-objects', 
                  files={'file': ('test.jpg', buf, 'image/jpeg')})

print(f"Status: {r.status_code}")
if r.status_code == 200:
    data = r.json()
    print(f"Objects: {data.get('total_objects')}")
    print("✅ YOLO Detection Working!")
else:
    print(f"Error: {r.text[:200]}")

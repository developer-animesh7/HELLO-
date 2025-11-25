"""
Create a test product image for Phase 2 testing
"""
from PIL import Image, ImageDraw, ImageFont
import os

# Create a 800x600 image with a phone-like object
img = Image.new('RGB', (800, 600), color='#f0f0f0')
draw = ImageDraw.Draw(img)

# Draw a smartphone shape
phone_x = 250
phone_y = 150
phone_w = 200
phone_h = 350

# Phone body (dark gray)
draw.rectangle([phone_x, phone_y, phone_x + phone_w, phone_y + phone_h], 
               fill='#2c3e50', outline='#000000', width=3)

# Screen (blue)
screen_margin = 15
draw.rectangle([phone_x + screen_margin, phone_y + screen_margin,
                phone_x + phone_w - screen_margin, phone_y + phone_h - screen_margin],
               fill='#3498db', outline='#000000', width=2)

# Home button (white circle)
button_y = phone_y + phone_h - 25
draw.ellipse([phone_x + phone_w//2 - 15, button_y - 15,
              phone_x + phone_w//2 + 15, button_y + 15],
             fill='#ecf0f1', outline='#000000', width=2)

# Camera (small black circle at top)
camera_y = phone_y + 20
draw.ellipse([phone_x + phone_w//2 - 5, camera_y - 5,
              phone_x + phone_w//2 + 5, camera_y + 5],
             fill='#000000')

# Save the image
output_path = os.path.join(os.path.dirname(__file__), '..', 'test_product_phone.jpg')
img.save(output_path, 'JPEG', quality=95)
print(f"✅ Created test product image: {output_path}")
print(f"   Size: 800x600")
print(f"   Object: Smartphone at ({phone_x}, {phone_y}, {phone_x + phone_w}, {phone_y + phone_h})")
print(f"   Center: ({phone_x + phone_w//2}, {phone_y + phone_h//2})")

"""Quick test for YOLOv8m-World integration."""
from backend.ai.visual_search.yolo_world_detector import get_yolo_stats

print("=" * 50)
print("Testing YOLOv8m-World Model...")
print("=" * 50)

try:
    stats = get_yolo_stats()
    print(f"✅ Model loaded: {stats['model']}")
    print(f"✅ Device: {stats['device']}")
    print(f"✅ Total classes: {stats['classes']}")
    print(f"✅ Sample classes: {', '.join(stats['class_names'][:10])}")
    print("\n" + "=" * 50)
    print("YOLOv8 is ready!")
    print("=" * 50)
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

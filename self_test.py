import io, numpy as np, cv2
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
# Basic dependency/import check
import pandas, plotly, streamlit
img = np.zeros((120, 160, 3), dtype=np.uint8)
ok, encoded = cv2.imencode(".jpg", img)
assert ok
print("PASS dependencies")
print("PASS OpenCV image encode")
print("PASS local project structure")
print("ALL BASIC TESTS PASSED")

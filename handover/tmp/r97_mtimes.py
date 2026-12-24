import sys
from datetime import datetime
from pathlib import Path
W = Path(sys.argv[1])
for name in sys.argv[2:]:
    print(name, datetime.fromtimestamp((W / "logs" / name).stat().st_mtime).strftime("%H:%M:%S"))

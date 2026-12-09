from collections import Counter

from streamlit.testing.v1 import AppTest

at = AppTest.from_file("../app.py", default_timeout=300)
at.run()
print("exception elements:", [e.value for e in at.exception])
print("title:", at.title[0].value if at.title else None)
print("metrics:", [m.label for m in at.metric])
print("dataframe rows:", len(at.dataframe[0].value) if at.dataframe else "none")
print("element types:", Counter(el.type for el in at.main))

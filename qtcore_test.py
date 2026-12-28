import sys

print("=== QtCore Diagnostic ===")
print("Python:", sys.version)

try:
    import PySide6
    print("PySide6 version:", PySide6.__version__)

    from PySide6.QtCore import Qt, QCoreApplication

    app = QCoreApplication([])
    print("QtCore initialization: SUCCESS")
    print("Qt version:", PySide6.QtCore.qVersion())

except Exception as error:
    print("QtCore initialization: FAILED")
    print(type(error).__name__, str(error))

input("Press Enter to exit...")

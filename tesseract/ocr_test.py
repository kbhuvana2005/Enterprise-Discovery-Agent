from PIL import Image
import pytesseract

pytesseract.pytesseract.tesseract_cmd = (
    r"D:\discovery-agent\tesseract\tesseract.exe"
)

print("Tesseract Version:")
print(pytesseract.get_tesseract_version())
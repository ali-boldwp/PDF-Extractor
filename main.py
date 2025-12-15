from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from io import BytesIO
import fitz  # PyMuPDF
import base64
import html

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

def extract_pdf_data(file: UploadFile):
    pdf_text = ""
    images_base64 = []
    image_placeholders = []

    # Open the PDF file using PyMuPDF (fitz)
    with BytesIO(file.file.read()) as data:
        doc = fitz.open(stream=data, filetype="pdf")

        for page_num in range(doc.page_count):
            page = doc.load_page(page_num)

            # First extract text
            page_text = page.get_text()
            pdf_text += page_text

            # Then handle images
            img_list = page.get_images(full=True)
            for img in img_list:
                xref = img[0]
                base_image = doc.extract_image(xref)
                img_bytes = base_image["image"]

                # Convert image to base64
                img_base64 = base64.b64encode(img_bytes).decode("utf-8")
                images_base64.append(f"data:image/png;base64,{img_base64}")

                # Insert placeholder where image should appear
                pdf_text += f"\n[IMAGE_{len(images_base64)-1}]\n"

    return pdf_text, images_base64

@app.post("/extract-pdf-data/", response_class=HTMLResponse)
async def extract_pdf_data_html(file: UploadFile = File(...)):
    # Extract data from the PDF
    print(f"Extracted Text: {file}")
    text, images = extract_pdf_data(file)

    # Debugging
    print(f"Extracted Text: {text[:500]}")
    print(f"Number of images extracted: {len(images)}")

    # HTML escape the text to prevent HTML injection issues
    escaped_text = html.escape(text)

    # Replace image placeholders with actual image tags
    for idx, img_base64 in enumerate(images):
        image_tag = f'<div><img src="{img_base64}" alt="Extracted Image {idx}" style="max-width: 500px; margin: 20px 0;"></div>'
        escaped_text = escaped_text.replace(f"[IMAGE_{idx}]", image_tag)

    # Construct HTML content
    html_content = f"""
    <html>
        <head>
            <title>PDF Extraction Results</title>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; padding: 20px; }}
                img {{ border: 1px solid #ddd; }}
            </style>
        </head>
        <body>
            <h1>Extracted PDF Content</h1>
            <div style="white-space: pre-wrap;">{escaped_text}</div>
        </body>
    </html>
    """

    return escaped_text

# Run FastAPI
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
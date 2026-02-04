import os
import time
import requests
import zipfile
import io
import subprocess
import openai
from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage
from django.conf import settings

APP_ID = settings.MATHPIX_APP_ID
APP_KEY = settings.MATHPIX_APP_KEY
OPENAI_API_KEY = settings.OPENAI_API_KEY

def submit_pdf_processing(file_path, headers):
    """
    Submit a PDF file for processing to the Mathpix API and return the pdf_id and initial status.
    """
    with open(file_path, 'rb') as f:
        files = {'file': f}
        response = requests.post(
            "https://api.mathpix.com/v3/pdf",
            files=files,
            data={
                "options_json": '{"conversion_formats": {"tex.zip": true}}'
            },
            headers=headers
        )

    if response.status_code != 200:
        raise Exception(f"Error {response.status_code}: {response.text}")

    response_json = response.json()
    pdf_id = response_json.get("pdf_id")
    if not pdf_id:
        raise Exception("Error: pdf_id not found in the response.")

    status = response_json.get("status")
    return pdf_id, status

def poll_pdf_status(pdf_id, headers):
    status = None
    while status != "completed":
        time.sleep(5)
        status_response = requests.get(
            f"https://api.mathpix.com/v3/pdf/{pdf_id}",
            headers=headers
        )
        status_json = status_response.json()
        status = status_json.get("status")

        if status == "error":
            raise Exception(f"Error during processing: {status_json.get('error')}")
    return status

def download_latex_content(pdf_id, headers):
    tex_zip_url = f"https://api.mathpix.com/v3/pdf/{pdf_id}.tex.zip"
    tex_zip_response = requests.get(tex_zip_url, headers=headers)

    if tex_zip_response.status_code == 200:
        zip_file = zipfile.ZipFile(io.BytesIO(tex_zip_response.content))
        zip_contents = zip_file.namelist()

        tex_filename = next((name for name in zip_contents if name.endswith('.tex')), None)
        if tex_filename:
            with zip_file.open(tex_filename) as tex_file:
                latex_content = tex_file.read().decode('utf-8')
                return latex_content
        else:
            raise Exception("No .tex file found in the zip archive.")
    else:
        raise Exception(f"Error fetching LaTeX zip file: {tex_zip_response.status_code}")

def process_pdf_to_latex(file_path, headers):
    """
    Orchestrates the PDF processing workflow: submission, status polling, and content downloading.
    """
    pdf_id, status = submit_pdf_processing(file_path, headers)
    poll_pdf_status(pdf_id, headers)
    latex_content = download_latex_content(pdf_id, headers)
    return latex_content

def setup_openai_client(api_key):
    """
    Set up the OpenAI client with the provided API key.
    """
    openai.api_key = api_key

def prepare_prompt(engtex, glossary):
    """
    Prepare the prompt for the OpenAI API call, including instructions and the content to translate.
    """
    prompt = f"""
You are a professional academic English-to-Ukrainian translator. Your task is to exactly echo my inputs, but to translate all plain text in Ukrainian.
Inputs will contain latex and markdown.

There is a linear algebra problem set: {engtex}. Your task is to translate it naturally according to the instructions provided.

# Instructions

- All LaTeX formatting, mathematical expressions, symbols, and variables MUST remain in their original form.
- Translate everything and preserve all content, do not skip any parts.
- You are allowed to fix any errors in the provided LaTeX code.
- Ensure the LaTeX document is structured correctly for immediate compilation, including appropriate sections, subsections, equations, and document formatting, use boxed for the title 'solutions' for each problem.
- Remember to add packages for UTF-8 encoding, Cyrillic font encoding, and Ukrainian language support.
- Keep the same formatting style throughout the whole document.
- Leave non-translatable elements like emails, names, and equations untouched.
- Remove the word 'latex' at the beginning of the document.
- Do not use triple backticks (` ``` `); just return the translated LaTeX content as plain text without word latex in the beginning.
- You are not allowed to alter content, skip any parts of it, change problems or any numbers given.
- Use the correct grammatical gender of words in sentences in Ukrainian.
- Use {glossary} for translation from English to Ukrainian.
- Include graphics section as a placeholder in places it is given.
- If MATLAB code is given, format it as code in LaTeX.
- Make your translation as natural, fluent and easy-to-follow as possible.

# Output Format

Produce an immediately compilable LaTeX document containing the translated problem set in Ukrainian. Include necessary LaTeX packages for UTF-8 encoding, Cyrillic font encoding, and Ukrainian language support. Ensure all LaTeX formatting, mathematical expressions, symbols, and variables remain unchanged. Non-translatable elements like emails, names, and equations should remain untouched. Do not use triple backticks or any code blocks; return the translated LaTeX content as plain text. Make the translation natural.

# Notes

- Ensure technical terms are accurately translated into Ukrainian as provided in the list.
- Make sure mathematical jargon is translated correctly, you MUST refer to the {glossary} for the terms provided there.
- Keep the same formatting style throughout the whole document.
- Make sure the document can be compiled right away in LaTeX, as the original version might lack document formatting and packages.
- Translate full document, do not skip any parts or change numbers, equations.
- You are only allowed to operate with the data given {engtex} according to the instructions.
- Use ONLY correct gender forms of words in Ukrainian, make sure there are no mistakes.
- Format MATLAB code as code in LaTeX if it is included in the document, you MUST correct this mistake.
- Keep your formatting consistent throughout the whole document:
    - Problem number must be as a section, the problem itself goes below it - not in the name; then solution to the problem in a subsection, and the solution itself below it, do not numerate sections, subsections, etc., use e.g., subsection*.
    - Do not change problem numeration, keep it original.
    - Keep the same font and size of the body text.
- Never use triple backticks (` ``` `) and/or the word latex, return only one plain LaTeX code that is ready for compilation.
- VERY IMPORTANT! Make your translation as natural as possible so it easily goes with the flow of Ukrainian language and sounds very fluent and natural.
- Make sure the code is ready for compilation with no errors.
- If you will translate badly and the student won't understand it in Ukrainian - you won't get delicious cookie, so make sure the translation is understandable and fluent in Ukrainian.
- In the end, make sure everything is done according to the instructions.
"""
    return prompt

def get_translated_text(prompt, model="gpt-4o"):
    """
    Send the prompt to the OpenAI API and retrieve the translated text.
    """
    response = openai.ChatCompletion.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": prompt
            }
        ]
    )
    translated_text = response.choices[0].message.content
    return translated_text

def clean_translated_text(translated_text):
    """
    Clean the translated text by removing any unwanted formatting.
    """
    clean_text = translated_text.strip('```latex').strip('plaintext').strip('```').strip()
    return clean_text

def compile_latex_to_pdf(latex_content):
    """
    Compile LaTeX content to a PDF and return it as a binary stream.
    """
    with io.BytesIO() as pdf_buffer:
        with open('temp.tex', 'w', encoding='utf-8') as f:
            f.write(latex_content)
        
        compile_command = ["pdflatex", "-interaction=nonstopmode", "temp.tex"]
        result = subprocess.run(
            compile_command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        if result.returncode == 0:
            with open('temp.pdf', 'rb') as pdf_file:
                pdf_buffer.write(pdf_file.read())
            # Clean up temporary files
            os.remove('temp.tex')
            os.remove('temp.pdf')
            if os.path.exists('temp.log'):
                os.remove('temp.log')
            if os.path.exists('temp.aux'):
                os.remove('temp.aux')
            pdf_buffer.seek(0)
            return pdf_buffer.read()
        else:
            # Clean up temporary files
            os.remove('temp.tex')
            if os.path.exists('temp.pdf'):
                os.remove('temp.pdf')
            if os.path.exists('temp.log'):
                os.remove('temp.log')
            if os.path.exists('temp.aux'):
                os.remove('temp.aux')
            raise Exception("LaTeX compilation error")

def save_latex_content(latex_content, filename):
    """
    Save the LaTeX content to a file.
    """
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(latex_content)

@csrf_exempt
def upload_pdf_view(request):
    if request.method == 'POST':
        pdf_file = request.FILES.get('pdf_file')
        if not pdf_file:
            return JsonResponse({'error': 'No PDF file uploaded.'}, status=400)

        # Save the uploaded PDF file
        file_path = default_storage.save('uploads/' + pdf_file.name, pdf_file)

        headers = {
            "app_id": APP_ID,
            "app_key": APP_KEY,
        }

        try:
            # Process PDF to LaTeX (synchronously for now)
            latex_content = process_pdf_to_latex(file_path, headers)
            if not latex_content:
                return JsonResponse({'error': 'Failed to retrieve LaTeX content.'}, status=500)

            # Proceed to translation and rendering
            # (You may want to redirect to a new view or render the template directly)
            return render(request, 'edit_pdf.html', {
                'latex_content': latex_content,
                # Additional context as needed
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        # Render a template with a form to upload PDF
        return render(request, 'ocrlatex/upload_pdf.html')


def process_pdf_task(request):
    """
    This view handles the processing of the PDF.
    """
    pdf_file = request.FILES.get('pdf_file')
    if not pdf_file:
        return JsonResponse({'error': 'No PDF file uploaded.'}, status=400)

    # Save the uploaded PDF file
    file_path = default_storage.save('uploads/' + pdf_file.name, pdf_file)

    headers = {
        "app_id": APP_ID,
        "app_key": APP_KEY,
    }

    try:
        # Process PDF to LaTeX
        latex_content = process_pdf_to_latex(file_path, headers)
        if not latex_content:
            return JsonResponse({'error': 'Failed to retrieve LaTeX content.'}, status=500)

        # Set up OpenAI client
        setup_openai_client(OPENAI_API_KEY)

        # Glossary of terms for linear algebra - you can add more terms if needed
        glossary = """
Adjacency matrix - Матриця суміжності.
Affine transformation - Афінне перетворення;
Augmented matrix - Розширена матриця;
Alternetively - Або ж;
Add up - додавати;
Basis - Базис;
Characteristic equation - Характеристичне рівняння;
Characteristic Polynomial - Характеристичний многочлен;
Column space - Простір стовпців;
Centered difference matrix - матриця центральної різниці;
Determinant - Визначник;
Diagonal matrix - Діагональна матриця;
Diagonalization - Діагоналізація;
Eigenvalue - Власне значення;
Eigenvector - Власний вектор;
Eigenspace - Власний простір;
Elimination - Виключення;
Entry - елемент;
Factorization - Факторизація;
Homogeneous - Однорідна;
Inconsistent - Неоднорідна;
Inverse matrix - Обернена матриця;
Invertible matrix - Невироджена матриця;
Invent - придумайте;
Least squares solution - Розв'язок методом найменших квадратів;
Linear transformation - Лінійне перетворення;
Negative - Від'ємний;
Nullity - Нульовість;
Orthogonal matrix - Ортогональна матриця;
Orthonormal vectors - Ортогональні вектори;
Partial pivoting - Часткове обертання;
Projection matrix - Проєкційна матриця;
Problem - Задача;
Problem set - Завдання;
Pivot - обертове число (півот).
Positive - Додатний;
Range of a matrix - Діапазон матриці;
Rank - Ранг;
Row echelon form - Зведена до східчастого виду (ref);
Reduced row echelon form - Зведена до зменшеного східчастого виду (rref);
Row equivalent matrices - Матриці, еквівалентні за рядком;
Steady state vector - вектор усталеного стану;
Singular matrix - Вироджена матриця;
Singular Value Decomposition or SVD - Сингулярне розкладання (SVD);
Span - Належать підпростору;
Span of a set of vectors - Проліт множини векторів;
Subspace - Підпростір;
Special - Особливий;
Statement - твердження;
Special solution - особливий розв'язок;
Transpose matrix - Транспонована матриця;
Triangle - Трикутник / трикутний;
Blank - Порожня графа;
Factor - Множник.
"""

        # Prepare the prompt
        prompt = prepare_prompt(latex_content, glossary)

        # Get the translated text from OpenAI
        translated_text = get_translated_text(prompt)

        # Clean the translated text
        clean_text = clean_translated_text(translated_text)

        # Save the LaTeX content to a file
        latex_filename = 'translated.tex'
        save_latex_content(clean_text, latex_filename)

        # Compile LaTeX to PDF
        pdf_file = compile_latex_to_pdf(clean_text)
        if not pdf_file:
            return JsonResponse({'error': 'Failed to compile LaTeX.'}, status=500)

        # Save the PDF file
        pdf_filename = 'translated.pdf'
        with open(pdf_filename, 'wb') as f:
            f.write(pdf_file)

        # Clean up the uploaded PDF file
        default_storage.delete(file_path)

        # Render the page with editable LaTeX and PDF
        return render(request, 'edit_pdf.html', {
            'latex_content': clean_text,
            'pdf_file': pdf_filename,
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def update_pdf_view(request):
    """
    This view updates the PDF when the LaTeX content is edited.
    """
    if request.method == 'POST':
        latex_content = request.POST.get('latex_content')
        if not latex_content:
            return JsonResponse({'error': 'No LaTeX content provided.'}, status=400)

        try:
            # Compile LaTeX to PDF
            pdf_file = compile_latex_to_pdf(latex_content)
            if not pdf_file:
                return JsonResponse({'error': 'Failed to compile LaTeX.'}, status=500)

            # Return the PDF file as a response
            response = HttpResponse(pdf_file, content_type='application/pdf')
            response['Content-Disposition'] = 'inline; filename="updated.pdf"'
            return response

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    else:
        return JsonResponse({'error': 'Invalid request method.'}, status=400)

def download_pdf_view(request):
    """
    This view allows the user to download the final PDF.
    """
    pdf_filename = 'translated.pdf'
    if os.path.exists(pdf_filename):
        with open(pdf_filename, 'rb') as f:
            pdf_data = f.read()
        response = HttpResponse(pdf_data, content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="final.pdf"'
        return response
    else:
        return JsonResponse({'error': 'PDF file not found.'}, status=404)

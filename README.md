# LaTeX Translate

A Django web application that converts PDF documents to LaTeX format using Mathpix OCR API and translates them to Ukrainian using OpenAI's GPT models.

## Features

- Upload PDF documents for processing
- Extract LaTeX content from PDFs using Mathpix API
- Translate LaTeX documents from English to Ukrainian (or other languages) using OpenAI and Claude API
- Edit LaTeX content in real-time
- Compile LaTeX to PDF
- Download translated PDFs

## Prerequisites

- Python 3.8 or higher
- Django 5.1.2 or higher
- pdflatex (for compiling LaTeX to PDF)
- Mathpix API account ([sign up here](https://mathpix.com/))
- OpenAI API account ([sign up here](https://platform.openai.com/))
- (optional for additional review and better translation) Claude API

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd latexapp
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   
   Create a `.env` file in the project root with the following variables:
   ```env
   DJANGO_SECRET_KEY=your-secret-key-here
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1
   YOUR_MATHPIX_APP_ID=your-mathpix-app-id
   YOUR_MATHPIX_APP_KEY=your-mathpix-app-key
   YOUR_OPENAI_API_KEY=your-openai-api-key
   ```

   **Note:** Generate a Django secret key using:
   ```python
   from django.core.management.utils import get_random_secret_key
   print(get_random_secret_key())
   ```

5. **Run migrations**
   ```bash
   python manage.py migrate
   ```

6. **Create a superuser (optional)**
   ```bash
   python manage.py createsuperuser
   ```

7. **Run the development server**
   ```bash
   python manage.py runserver
   ```

   The application will be available at `http://127.0.0.1:8000/`

## Usage

1. Navigate to the upload page
2. Upload a PDF file containing mathematical content
3. Wait for the PDF to be processed (converted to LaTeX)
4. Review and edit the LaTeX content if needed
5. The document will be automatically translated to Ukrainian
6. Download the final translated PDF

## Project Structure

```
latexapp/
├── latexapp/          # Main Django project directory
│   ├── settings.py    # Django settings
│   ├── urls.py        # URL configuration
│   └── wsgi.py        # WSGI configuration
├── ocrlatex/          # Main application
│   ├── models.py      # Database models
│   ├── views.py       # View functions
│   ├── urls.py        # App URL patterns
│   └── templates/     # HTML templates
├── media/             # Uploaded files (gitignored)
├── manage.py          # Django management script
├── requirements.txt   # Python dependencies
└── README.md          # This file
```

## API Keys

This application requires API keys from:

- **Mathpix**: For PDF to LaTeX conversion
  - Sign up at [mathpix.com](https://mathpix.com/)
  - Get your App ID and App Key from the dashboard

- **OpenAI and Claude**: For translation services
  - Sign up at [platform.openai.com](https://platform.openai.com/)
  - Generate an API key from the API keys section

## Configuration

### Environment Variables

- `DJANGO_SECRET_KEY`: Django secret key for cryptographic signing
- `DEBUG`: Set to `True` for development, `False` for production
- `ALLOWED_HOSTS`: Comma-separated list of allowed hosts
- `YOUR_MATHPIX_APP_ID`: Your Mathpix application ID
- `YOUR_MATHPIX_APP_KEY`: Your Mathpix application key
- `YOUR_OPENAI_API_KEY`: Your OpenAI API key

### LaTeX Compilation

Make sure `pdflatex` is installed on your system:

- **macOS**: `brew install basictex` or `brew install mactex`
- **Linux**: `sudo apt-get install texlive-latex-base` (Ubuntu/Debian)
- **Windows**: Install [MiKTeX](https://miktex.org/) or [TeX Live](https://www.tug.org/texlive/)

## Development

### Running Tests

```bash
python manage.py test
```

### Code Style

This project follows PEP 8 style guidelines. Consider using:
- `black` for code formatting
- `flake8` for linting
- `pylint` for code analysis

## Security Notes

- Never commit your `.env` file to version control
- Use environment variables for all sensitive data
- Set `DEBUG=False` in production
- Configure `ALLOWED_HOSTS` properly for production
- Use a strong `SECRET_KEY` in production

## License

This project is licensed under the MIT License.

## Contributing

Contributions are welcome!

## Support

For issues and questions, please open an issue on the GitHub repository.

## Acknowledgments

- [Mathpix](https://mathpix.com/) for PDF to LaTeX conversion
- [OpenAI](https://openai.com/) for translation services
- [Django](https://www.djangoproject.com/) web framework

import os; 
from dotenv import load_dotenv; 
load_dotenv(); 
if os.getenv('GOOGLE_BOOKS_API_KEY'):
    print("GOOGLE_BOOKS_API_KEY is set", os.getenv('GOOGLE_BOOKS_API_KEY'))
else:
    print("GOOGLE_BOOKS_API_KEY is not set")
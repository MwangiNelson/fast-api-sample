#Amua Backend

## Description

This is the backend revaamp for the amua project an aplication aimed at providing data analysis to the user transaction statements. this backend is built using fastapi a modern python web framework. The RESTful API is built to provide various services to the frontend and the database.

## Installation

1. Clone the repository: `git clone https://github.com/username/amua-backend.git`
2. Change into the directory: `cd amua-backend`
3. Create a virtual environment: `python3 -m venv venv`
4. Activate the virtual environment: `source venv/bin/activate`
5. For windows users: `venv\Scripts\activate` Replace venv with the name of the virtual environment.
6. Install the dependencies: `pip install -r requirements.txt`
7. Create a `.env` file and add the following environment variables:

   ```env
   DATABASE_URL=sqlite:///./amua.db
   SECRET_KEY=your_secret_key
   ALGORITHM=HS256
   ACCESS_TOKEN_EXPIRE_MINUTES=30
   SENDER_EMAIL=your_email
   SENDER_PASSWORD=your_password
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   ADMIN_EMAIL=your_email
   ADMIN_PASSWORD=your_password

   MAILCHECK_API_KEY=your_mailcheck_api_key
   DOMAIN=your_frontend_domain_for_emailverification
   ALLOWED_ORIGINS=your_frontend_domain OR *

   TEST_DATABASE_URL=sqlite:///./test_amua.db



   ```

8. Run the application: `uvicorn main:app --reload`

## Usage

The application can be accessed on `http://localhost:8000`. The API documentation can be accessed on `http://localhost:8000/docs` or `http://localhost:8000/redoc`.

## Testing

To run the tests, run the following command: `pytest -v`

## Contributing

1. Fork this repository: `git clone amua-backend-git-url`
2. Create a new branch: `git checkout -b new-branch`
3. Make your changes
4. Commit your changes: `git commit -m "Add new feature"`
5. Push to the new branch: `git push origin new-branch`
6. Submit a pull request

**Note:** You can also contribute by creating an issue on the repository.

## License

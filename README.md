#Amua Backend

## Description

This is the backend revaamp for the amua project an aplication aimed at providing data analysis to the user transaction statements. this backend is built using fastapi a modern python web framework. The RESTful API is built to provide various services to the frontend and the database.

## Installation

1. Clone the repository: `git clone https://github.com/username/amua-backend.git`
2. Change into the directory: `cd amua-backend`
3. Create a virtual environment: `python3 -m venv venv`
4. Activate the virtual environment: `source venv/bin/activate`
5. Install the dependencies: `pip install -r requirements.txt`
6. Create a `.env` file and add the following environment variables:
   ```
   DATABASE_URL=sqlite:///./amua.db
   SECRET
   ```
7. Run the application: `uvicorn main:app --reload`

## Usage

# LawyerLookup
This Repo is the development of AI Agent that provides insight on state databases including specific statutes and laws. 

As of April 2026 the data cataloged is Geogia State wide laws and statutes along with some county specific laws. There is also a Japan setting that the model looks at tourist related laws in Japan that most people would have questions about. There are plans to expand our database to all 50 States and other common tousist spots around the world (their countries).

Hosted Locally:
frontend/ — a React app (Create React App). This is the UI that users see in the browser. It talks to api.py to fetch and display laws.

start.sh — a shell script that probably starts both the backend (api.py) and frontend together in one command. Essentially the "run the app" button.

app.py is the Python backend server. This is the brain of the app — handles API requests, likely queries the law databases and serves data to the frontend.


/database - cataloged laws and statutes
<img width="1241" height="1453" alt="image" src="https://github.com/user-attachments/assets/9586b02f-ba33-49b9-ab27-da6b649c39c9" />

import uuid
from flask import Flask, request, jsonify
from flask_cors import CORS
from cassandra.cluster import Cluster
from cassandra.query import dict_factory

# Initialize Flask
app = Flask(__name__)
CORS(app)

# --- Database Connection ---
session = None

try:
    print("Attempting to connect to Cassandra...")
    cluster = Cluster(['127.0.0.1'])
    session = cluster.connect()
    
    # Setup Keyspace and Table
    session.execute("""
        CREATE KEYSPACE IF NOT EXISTS todo_app 
        WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1}
    """)
    session.set_keyspace('todo_app')
    session.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id uuid PRIMARY KEY,
            title text,
            completed boolean,
            created_at timestamp
        )
    """)
    session.row_factory = dict_factory
    print("✅ SUCCESS: Connected to Cassandra Database.")

except Exception as e:
    print(f"❌ CRITICAL ERROR: Could not connect to Cassandra.")
    print(f"Error details: {e}")
    print("Please ensure Cassandra is installed and running on localhost:9042")
    # We allow the app to run so the root URL can display the error, 
    # but API endpoints will fail if session is None.

# --- Routes ---

@app.route('/')
def home():
    """Status Page"""
    if session:
        return """
        <div style="font-family: sans-serif; text-align: center; padding: 50px;">
            <h1>Backend is Running!</h1>
            <h3 style="color: green;">🟢 Connected to Cassandra</h3>
            <p>You can now open your <b>index.html</b> file.</p>
        </div>
        """
    else:
        return """
        <div style="font-family: sans-serif; text-align: center; padding: 50px;">
            <h1>Backend Error</h1>
            <h3 style="color: red;">🔴 Could not connect to Cassandra</h3>
            <p>Please check your terminal for error details and ensure Cassandra is running.</p>
        </div>
        """, 500

@app.route('/todos', methods=['GET'])
def get_todos():
    # Fetch all todos
    rows = session.execute("SELECT * FROM todos")
    result = [row for row in rows]
    # Sort by date (descending)
    result.sort(key=lambda x: x['created_at'], reverse=True)
    return jsonify(result)

@app.route('/todos', methods=['POST'])
def add_todo():
    # Create a new todo
    data = request.json
    new_id = uuid.uuid4()
    
    query = "INSERT INTO todos (id, title, completed, created_at) VALUES (%s, %s, %s, toTimestamp(now()))"
    session.execute(query, (new_id, data['title'], False))
    
    return jsonify({'id': str(new_id), 'title': data['title'], 'completed': False})

@app.route('/todos/<string:todo_id>', methods=['PUT'])
def update_todo(todo_id):
    # Update completed status
    data = request.json
    query = "UPDATE todos SET completed = %s WHERE id = %s"
    session.execute(query, (data['completed'], uuid.UUID(todo_id)))
    return jsonify({'success': True})

@app.route('/todos/<string:todo_id>', methods=['DELETE'])
def delete_todo(todo_id):
    # Delete a todo
    query = "DELETE FROM todos WHERE id = %s"
    session.execute(query, (uuid.UUID(todo_id),))
    return jsonify({'success': True})

if __name__ == '__main__':
    print("Starting Flask server on http://localhost:5000")
    app.run(debug=True, port=5000)
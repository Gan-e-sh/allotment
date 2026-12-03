from flask import Flask, render_template, request, jsonify
from algorithms import allocate

app = Flask(__name__)
app.json.sort_keys = False

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/allocate", methods=["POST"])
def run_allocation():
    data = request.get_json(silent=True) or {}
    students = data.get("students", [])
    halls = data.get("halls", [])
    if not isinstance(students, list) or not isinstance(halls, list):
        return jsonify({"error": "Students and halls must be lists."}), 400
    if not students or not halls:
        return jsonify({"error": "Add at least one student and one hall."}), 400
    try:
        clean_students = []
        seen = set()
        for item in students:
            sid = str(item.get("id", "")).strip()
            name = str(item.get("name", "")).strip()
            subject = str(item.get("subject", "")).strip()
            if not sid or not name or not subject:
                raise ValueError("Every student needs an ID, name, and subject.")
            if sid in seen:
                raise ValueError(f"Duplicate student ID: {sid}")
            seen.add(sid)
            clean_students.append({"id": sid, "name": name, "subject": subject})
        clean_halls = []
        hall_names = set()
        for item in halls:
            name = str(item.get("name", "")).strip()
            capacity = int(item.get("capacity", 0))
            if not name or capacity < 1:
                raise ValueError("Every hall needs a name and a positive capacity.")
            if name in hall_names:
                raise ValueError(f"Duplicate hall name: {name}")
            hall_names.add(name)
            clean_halls.append({"name": name, "capacity": capacity})
        if sum(h["capacity"] for h in clean_halls) < len(clean_students):
            raise ValueError("Total hall capacity is smaller than the number of students.")
        result = allocate(clean_students, clean_halls)
        return jsonify(result)
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400

if __name__ == "__main__":
    app.run(debug=True)

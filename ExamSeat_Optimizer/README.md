# ExamSeat Optimizer

A beginner-friendly Flask web application for a Design and Analysis of Algorithms (DAA) project. It assigns students to examination hall seats and compares three approaches.

## Features
- Add student ID, name and subject.
- Add halls and their seat capacities.
- Apply the rule: students writing the same subject must not sit in consecutive seats in the same hall.
- Compare Greedy, Brute Force and a memoized bitmask exact search labelled Dynamic Programming.
- View hall-wise seating plans and download the seating plan and comparison as CSV, or print/save as PDF.
- Load sample data to test the application.

## Requirements
- Python 3.9 or newer
- pip

## Run on Windows (PowerShell)

Open PowerShell in this folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

If PowerShell blocks virtual-environment activation, run the commands below instead:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open the address printed in the terminal, normally:

`http://127.0.0.1:5000`

Press `Ctrl + C` in the terminal to stop the server.

## Algorithm notes (important for your DAA report)

### Greedy - O(n·k)
Seat by seat, place the subject with the most students left that differs from the previous seat in the hall. Students of a subject are taken in natural ID order (S2 before S10). An empty seat is used only if nothing else fits. Very fast, but a heuristic.

### Brute Force - worst case O(n!)
Backtracking that tries every unused student (or an empty seat) at each position. It has a 2 second limit; on large inputs it reports "Did not finish in time", which shows the factorial growth.

### Dynamic Programming
Students of the same subject are interchangeable, so the state is (seat, students left per subject, previous subject). Failed states are memoised, so each is explored once. This handles hundreds of students when there are only a few subjects. It has a 10 second limit.

### Divide and Conquer
This version does not claim to implement Divide and Conquer as a valid solver. Splitting students or halls into independent groups can create adjacency conflicts at the boundaries when the groups are combined. A correct divide-and-conquer version needs a carefully defined split and combine procedure. Discuss this limitation rather than falsely claiming that ordinary grouping solves the original problem.

## Simplifying assumptions
- A hall is modelled as one row of consecutive seats. Real halls have multiple rows; the adjacency model can be extended to a grid by checking left/right/front/back neighbours.
- Halls are filled in the order listed; an empty seat is allowed when it is needed to avoid a same-subject neighbour.
- The system currently checks same-subject adjacency only. It does not handle exam dates, accessibility requirements, invigilators, department separation or room features.
- Execution times vary by computer and input. Do not compare tiny millisecond differences as universal performance results.

## Project structure

```text
ExamSeat_Optimizer/
├── app.py
├── algorithms.py
├── requirements.txt
├── README.md
├── templates/
│   └── index.html
└── static/
    ├── app.js
    └── style.css
```


## Uploading CSV files

The website has separate CSV upload controls for students and halls.

### Student CSV (`students.csv`)

Required headers: `id,name,subject`

Example:

```csv
id,name,subject
S1,Aarav,Mathematics
S2,Diya,Mathematics
S3,Kabir,Physics
```

### Hall CSV (`halls.csv`)

Required headers: `name,capacity`

Example:

```csv
name,capacity
Hall A,5
Hall B,4
Hall C,3
```

Upload the student CSV in the Student information section and the hall CSV in the Examination halls section. Uploading a CSV replaces the rows currently shown in that section. You can still edit the imported rows manually before running the algorithms.

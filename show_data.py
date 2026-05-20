import pymongo
from pprint import pprint

try:
    # Connect to MongoDB
    client = pymongo.MongoClient('mongodb://localhost:27017/')
    db = client['sahayak_db']
    
    print("=" * 60)
    print("SAHAYAK APPLICATION DATA")
    print("=" * 60)
    
    # Show all collections
    collections = db.list_collection_names()
    print(f"Available collections: {collections}")
    print()
    
    # Show students data
    print("STUDENTS COLLECTION:")
    print("-" * 20)
    students = list(db['students'].find())
    if students:
        for i, student in enumerate(students, 1):
            print(f"Student {i}:")
            pprint(student)
            print()
    else:
        print("No students found")
    print()
    
    # Show users data
    print("USERS COLLECTION:")
    print("-" * 20)
    users = list(db['users'].find())
    if users:
        for i, user in enumerate(users, 1):
            print(f"User {i}:")
            pprint(user)
            print()
    else:
        print("No users found")
    print()
    
    # Show generated content data
    print("GENERATED CONTENT COLLECTION:")
    print("-" * 30)
    contents = list(db['generated_content'].find())
    if contents:
        for i, content in enumerate(contents, 1):
            print(f"Content {i}:")
            pprint(content)
            print()
    else:
        print("No generated content found")
    print()
    
    # Show assignments data
    print("ASSIGNMENTS COLLECTION:")
    print("-" * 20)
    assignments = list(db['assignments'].find())
    if assignments:
        for i, assignment in enumerate(assignments, 1):
            print(f"Assignment {i}:")
            pprint(assignment)
            print()
    else:
        print("No assignments found")
    print()
    
    # Show quiz results data
    print("QUIZ RESULTS COLLECTION:")
    print("-" * 20)
    quiz_results = list(db['quiz_results'].find())
    if quiz_results:
        for i, quiz_result in enumerate(quiz_results, 1):
            print(f"Quiz Result {i}:")
            pprint(quiz_result)
            print()
    else:
        print("No quiz results found")
    print()
    
    # Show worksheet submissions data
    print("WORKSHEET SUBMISSIONS COLLECTION:")
    print("-" * 35)
    worksheet_submissions = list(db['worksheet_submissions'].find())
    if worksheet_submissions:
        for i, submission in enumerate(worksheet_submissions, 1):
            print(f"Worksheet Submission {i}:")
            pprint(submission)
            print()
    else:
        print("No worksheet submissions found")
    print()
    
    # Show worksheet evaluations data
    print("WORKSHEET EVALUATIONS COLLECTION:")
    print("-" * 35)
    worksheet_evaluations = list(db['worksheet_evaluations'].find())
    if worksheet_evaluations:
        for i, evaluation in enumerate(worksheet_evaluations, 1):
            print(f"Worksheet Evaluation {i}:")
            pprint(evaluation)
            print()
    else:
        print("No worksheet evaluations found")
    print()
    
    # Show processed textbooks data
    print("PROCESSED TEXTBOOKS COLLECTION:")
    print("-" * 30)
    textbooks = list(db['processed_textbooks'].find())
    if textbooks:
        for i, textbook in enumerate(textbooks, 1):
            print(f"Textbook {i}:")
            pprint(textbook)
            print()
    else:
        print("No processed textbooks found")
    print()
    
    # Show teacher profiles data
    print("TEACHER PROFILES COLLECTION:")
    print("-" * 25)
    profiles = list(db['teacher_profiles'].find())
    if profiles:
        for i, profile in enumerate(profiles, 1):
            print(f"Teacher Profile {i}:")
            pprint(profile)
            print()
    else:
        print("No teacher profiles found")
    print()
    
    print("=" * 60)
    print("END OF DATA DISPLAY")
    print("=" * 60)
    
except Exception as e:
    print(f"Error connecting to MongoDB: {e}")
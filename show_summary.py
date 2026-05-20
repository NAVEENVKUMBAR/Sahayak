import pymongo

try:
    # Connect to MongoDB
    client = pymongo.MongoClient('mongodb://localhost:27017/')
    db = client['sahayak_db']
    
    print("=" * 50)
    print("SAHAYAK DATA SUMMARY")
    print("=" * 50)
    
    # Count documents in each collection
    collections = [
        'students', 
        'users', 
        'generated_content', 
        'assignments', 
        'quiz_results', 
        'worksheet_submissions', 
        'worksheet_evaluations',
        'processed_textbooks',
        'teacher_profiles'
    ]
    
    for collection_name in collections:
        count = db[collection_name].count_documents({})
        print(f"{collection_name.replace('_', ' ').title():<25}: {count}")
    
    print("=" * 50)
    
    # Show teacher profile if exists
    teacher_profile = db['teacher_profiles'].find_one()
    if teacher_profile:
        print("\nTeacher Profile:")
        print(f"  Name: {teacher_profile.get('name', 'N/A')}")
        print(f"  Email: {teacher_profile.get('email', 'N/A')}")
        print(f"  Subject: {teacher_profile.get('subject', 'N/A')}")
        print(f"  School: {teacher_profile.get('school', 'N/A')}")
    
    # Show recent students
    print("\nRecent Students:")
    students = list(db['students'].find().sort('_id', -1).limit(5))
    if students:
        for student in students:
            print(f"  {student.get('name', 'N/A')} ({student.get('email', 'N/A')}) - {student.get('grade', 'N/A')}")
    else:
        print("  No students found")
    
    # Show recent content
    print("\nRecent Generated Content:")
    contents = list(db['generated_content'].find().sort('_id', -1).limit(5))
    if contents:
        for content in contents:
            print(f"  {content.get('title', 'N/A')} ({content.get('type', 'N/A')}) - {content.get('created_date', 'N/A')}")
    else:
        print("  No content found")
    
    print("=" * 50)
    
except Exception as e:
    print(f"Error connecting to MongoDB: {e}")
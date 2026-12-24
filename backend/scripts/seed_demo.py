import os

import bcrypt
from sqlalchemy import create_engine, text

engine = create_engine(os.getenv("DATABASE_URL", "postgresql+psycopg://learning_center:change-me@localhost:5432/learning_center"))

password_hash = bcrypt.hashpw(b"demo-pass", bcrypt.gensalt()).decode()
sql = f"""
INSERT INTO roles (code, name) VALUES
('student', 'Student'), ('teacher', 'Teacher'), ('admin', 'Admin')
ON CONFLICT (code) DO NOTHING;

INSERT INTO users (email, full_name, password_hash) VALUES
('admin@example.test', 'Demo Admin', '{password_hash}'),
('teacher@example.test', 'Demo Teacher', '{password_hash}'),
('student@example.test', 'Demo Student', '{password_hash}')
ON CONFLICT (email) DO NOTHING;

INSERT INTO user_roles (user_id, role_id)
SELECT u.id, r.id FROM users u CROSS JOIN roles r
WHERE (u.email = 'admin@example.test' AND r.code = 'admin')
   OR (u.email = 'teacher@example.test' AND r.code = 'teacher')
   OR (u.email = 'student@example.test' AND r.code = 'student')
ON CONFLICT DO NOTHING;

INSERT INTO courses (title, description)
SELECT 'Frontend asoslari', 'Demo frontend kursi'
WHERE NOT EXISTS (SELECT 1 FROM courses WHERE title = 'Frontend asoslari');

INSERT INTO lessons (course_id, title, sort_order)
SELECT id, 'React kirish', 1 FROM courses WHERE title = 'Frontend asoslari'
AND NOT EXISTS (
    SELECT 1 FROM lessons
    WHERE lessons.course_id = courses.id AND lessons.title = 'React kirish'
);
"""

with engine.begin() as connection:
    connection.execute(text(sql))
print("Demo seed ma'lumotlari qo'shildi.")


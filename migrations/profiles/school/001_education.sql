-- Education profile tables (reference DDL).

CREATE TABLE academic_years (
	id INTEGER NOT NULL, 
	name VARCHAR(64) NOT NULL, 
	is_current BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE academic_classes (
	id INTEGER NOT NULL, 
	name VARCHAR(64) NOT NULL, 
	academic_year_id INTEGER, 
	teacher_party_id INTEGER, 
	fee_amount VARCHAR(40) NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(academic_year_id) REFERENCES academic_years (id), 
	FOREIGN KEY(teacher_party_id) REFERENCES parties (id)
);

CREATE TABLE enrollments (
	id INTEGER NOT NULL, 
	student_party_id INTEGER NOT NULL, 
	class_id INTEGER NOT NULL, 
	enrolled_on DATE NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(student_party_id) REFERENCES parties (id), 
	FOREIGN KEY(class_id) REFERENCES academic_classes (id)
);

CREATE INDEX ix_enrollments_student_party_id ON enrollments (student_party_id);

CREATE INDEX ix_enrollments_class_id ON enrollments (class_id);

CREATE TABLE attendance_records (
	id INTEGER NOT NULL, 
	enrollment_id INTEGER NOT NULL, 
	record_date DATE NOT NULL, 
	status VARCHAR(16) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(enrollment_id) REFERENCES enrollments (id)
);

CREATE INDEX ix_attendance_records_enrollment_id ON attendance_records (enrollment_id);

CREATE TABLE exams (
	id INTEGER NOT NULL, 
	class_id INTEGER NOT NULL, 
	name VARCHAR(64) NOT NULL, 
	max_marks VARCHAR(40) NOT NULL, 
	exam_date DATE, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(class_id) REFERENCES academic_classes (id)
);

CREATE INDEX ix_exams_class_id ON exams (class_id);

CREATE TABLE exam_results (
	id INTEGER NOT NULL, 
	exam_id INTEGER NOT NULL, 
	student_party_id INTEGER NOT NULL, 
	marks VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(exam_id) REFERENCES exams (id), 
	FOREIGN KEY(student_party_id) REFERENCES parties (id)
);

CREATE INDEX ix_exam_results_exam_id ON exam_results (exam_id);

CREATE INDEX ix_exam_results_student_party_id ON exam_results (student_party_id);

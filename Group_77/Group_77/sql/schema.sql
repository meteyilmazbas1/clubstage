-- ClubStage relational schema (Phase 2 schema; integer surrogate keys are AUTO_INCREMENT
-- so the web application can insert rows without choosing ids by hand).

DROP DATABASE IF EXISTS clubstage;
CREATE DATABASE clubstage CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE clubstage;

CREATE TABLE Members (
    student_id CHAR(5),
    name        CHAR(40),
    email       CHAR(60),
    department CHAR(40),
    join_date   DATE,
    PRIMARY KEY (student_id),
    UNIQUE (email)
);

CREATE TABLE Instruments (
    instrument_id  INTEGER AUTO_INCREMENT,
    type           CHAR(20),
    brand          CHAR(20),
    purchase_year  INTEGER,
    PRIMARY KEY (instrument_id)
);

-- The two CHECKs are enforced by MySQL 8.0.16+ and MariaDB 10.2+ (older MySQL ignores them).
-- "One member at a time per instrument" cannot be written as a CHECK; the web app enforces it.
CREATE TABLE Loans (
    loan_id        INTEGER AUTO_INCREMENT,
    borrow_date    DATE NOT NULL,
    due_date       DATE NOT NULL,
    return_date    DATE,
    student_id     CHAR(5)  NOT NULL,
    instrument_id  INTEGER  NOT NULL,
    PRIMARY KEY (loan_id),
    FOREIGN KEY (student_id)    REFERENCES Members(student_id)        ON DELETE NO ACTION,
    FOREIGN KEY (instrument_id) REFERENCES Instruments(instrument_id) ON DELETE NO ACTION,
    CONSTRAINT chk_loan_due    CHECK (due_date >= borrow_date),
    CONSTRAINT chk_loan_return CHECK (return_date IS NULL OR return_date >= borrow_date)
);

CREATE TABLE Bands (
    band_id INTEGER AUTO_INCREMENT,
    name     CHAR(40),
    genre    CHAR(20),
    PRIMARY KEY (band_id),
    UNIQUE (name)
);

CREATE TABLE Venues (
    venue_id INTEGER AUTO_INCREMENT,
    name      CHAR(40),
    location CHAR(60),
    capacity INTEGER,
    PRIMARY KEY (venue_id),
    UNIQUE (name)
);

CREATE TABLE Concerts (
    concert_id    INTEGER AUTO_INCREMENT,
    name          CHAR(60),
    concert_date DATE,
    venue_id      INTEGER NOT NULL,
    PRIMARY KEY (concert_id),
    FOREIGN KEY (venue_id) REFERENCES Venues(venue_id) ON DELETE NO ACTION
);

CREATE TABLE Songs (
    song_id INTEGER AUTO_INCREMENT,
    title    CHAR(60),
    artist   CHAR(40),
    PRIMARY KEY (song_id)
);

CREATE TABLE Rehearsal_Holds (
    rehearsal_no    INTEGER,
    band_id         INTEGER NOT NULL,
    rehearsal_date DATE,
    duration        INTEGER,
    venue_id        INTEGER NOT NULL,
    PRIMARY KEY (rehearsal_no, band_id),
    FOREIGN KEY (band_id) REFERENCES Bands(band_id)    ON DELETE CASCADE,
    FOREIGN KEY (venue_id) REFERENCES Venues(venue_id) ON DELETE NO ACTION
);

CREATE TABLE Plays_In (
    student_id CHAR(5),
    band_id     INTEGER,
    role        CHAR(20),
    PRIMARY KEY (student_id, band_id),
    FOREIGN KEY (student_id) REFERENCES Members(student_id),
    FOREIGN KEY (band_id)    REFERENCES Bands(band_id)
);

CREATE TABLE Performs (
    band_id        INTEGER,
    concert_id     INTEGER,
    program_order INTEGER,
    set_length     INTEGER,
    PRIMARY KEY (band_id, concert_id),
    UNIQUE (concert_id, program_order),
    FOREIGN KEY (band_id)    REFERENCES Bands(band_id),
    FOREIGN KEY (concert_id) REFERENCES Concerts(concert_id)
);

CREATE TABLE Played (
    band_id     INTEGER,
    concert_id INTEGER,
    song_id     INTEGER,
    PRIMARY KEY (band_id, concert_id, song_id),
    FOREIGN KEY (band_id, concert_id) REFERENCES Performs(band_id, concert_id),
    FOREIGN KEY (song_id)              REFERENCES Songs(song_id)
);

CREATE TABLE Organizes (
    student_id CHAR(5),
    concert_id INTEGER,
    task        CHAR(20),
    PRIMARY KEY (student_id, concert_id),
    FOREIGN KEY (student_id) REFERENCES Members(student_id),
    FOREIGN KEY (concert_id) REFERENCES Concerts(concert_id)
);

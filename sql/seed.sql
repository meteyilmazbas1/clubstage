-- Sample data for ClubStage (all names/emails besides the group members are fictional).
USE clubstage;

-- ---------------------------------------------------------------------------------------------
-- Student ids are defined ONCE, here. Every table below refers to the @id_... variables, so
-- changing a member's id only needs a change on this SET line (keep ids 5 characters: CHAR(5)).
-- Also update the same id in nosql/concert_reviews.json (MongoDB has no foreign keys);
-- `python init_db.py` prints a warning if a review still points to an id that does not exist.
-- (Variables live as long as the connection: run this whole file in one go, e.g. init_db.py.)
-- ---------------------------------------------------------------------------------------------
SET @id_mete   = '34349', @id_metin = '34541', @id_ekin  = '34433', @id_deniz = '34102',
    @id_zeynep = '34215', @id_can   = '34288', @id_elif  = '34367', @id_burak = '34410',
    @id_selin  = '34502', @id_mert  = '34120';

INSERT INTO Members (student_id, name, email, department, join_date) VALUES
(@id_mete, 'Mete Yılmazbaş',     'mete.y@example.edu',     'Computer Engineering',   '2024-10-02'),
(@id_metin, 'Metin Caner Aydın',  'metin.a@example.edu',    'Computer Engineering',   '2024-10-02'),
(@id_ekin, 'Ekin Yücesan',       'ekin.y@example.edu',     'Computer Engineering',   '2024-10-09'),
(@id_deniz, 'Deniz Kaya',         'deniz.k@example.edu',    'Industrial Engineering', '2024-09-25'),
(@id_zeynep, 'Zeynep Arslan',      'zeynep.a@example.edu',   'Molecular Biology',      '2024-10-11'),
(@id_can, 'Can Demir',          'can.d@example.edu',      'Electronics Engineering','2024-10-15'),
(@id_elif, 'Elif Şahin',         'elif.s@example.edu',     'Visual Arts',            '2024-11-03'),
(@id_burak, 'Burak Öztürk',       'burak.o@example.edu',    'Management',             '2024-11-20'),
(@id_selin, 'Selin Aksoy',        'selin.a@example.edu',    'Psychology',             '2025-02-10'),
(@id_mert, 'Mert Çelik',         'mert.c@example.edu',     'Mechatronics',           '2025-02-17');

INSERT INTO Instruments (instrument_id, type, brand, purchase_year) VALUES
(1,  'Acoustic Guitar', 'Yamaha',  2019),
(2,  'Electric Guitar', 'Fender',  2021),
(3,  'Bass Guitar',     'Ibanez',  2020),
(4,  'Drum Kit',        'Pearl',   2018),
(5,  'Keyboard',        'Roland',  2022),
(6,  'Violin',          'Stentor', 2017),
(7,  'Cajon',           'Meinl',   2023),
(8,  'Microphone',      'Shure',   2021),
(9,  'Synthesizer',     'Korg',    2020),
(10, 'Amplifier',       'Marshall',2019),
(11, 'Saxophone',       'Yamaha',  2016),
(12, 'Trumpet',         'Bach',    2015),
(13, 'Digital Piano',   'Casio',   2024),
(14, 'Ukulele',         'Kala',    2023),
(15, 'Mixer',           'Behringer', 2022);

-- Rules kept by this data (and enforced by the web app):
--   due_date >= borrow_date, return_date (if any) >= borrow_date,
--   loans of the same instrument never overlap -> at most one open loan (return_date NULL) each.
-- Mix for the demo: returned on time, returned late, active, overdue, never-lent instruments (10, 13, 14, 15).
INSERT INTO Loans (loan_id, borrow_date, due_date, return_date, student_id, instrument_id) VALUES
(1,  '2026-09-20', '2026-10-04', '2026-10-03', @id_deniz, 1),
(2,  '2026-10-05', '2026-10-19', '2026-10-18', @id_zeynep, 2),
(3,  '2026-12-05', '2026-12-19', NULL,         @id_can, 3),
(4,  '2026-11-25', '2026-12-09', NULL,         @id_elif, 5),
(5,  '2026-12-01', '2026-12-22', NULL,         @id_burak, 7),
(6,  '2026-10-20', '2026-11-03', '2026-11-02', @id_selin, 1),
(7,  '2026-11-10', '2026-11-24', '2026-11-24', @id_mert, 6),
(8,  '2026-11-01', '2026-11-15', '2026-11-14', @id_mete, 2),
(9,  '2026-12-10', '2027-01-10', NULL,         @id_zeynep, 11),
(10, '2026-12-01', '2026-12-08', NULL,         @id_mert, 6),
(11, '2026-09-01', '2026-09-15', '2026-09-14', @id_ekin, 4),
(12, '2026-12-12', '2027-01-12', NULL,         @id_metin, 2),
(13, '2026-10-01', '2026-10-15', '2026-10-20', @id_elif, 9),
(14, '2026-12-15', '2027-01-05', NULL,         @id_deniz, 8),
(15, '2026-11-02', '2026-11-16', '2026-11-30', @id_can, 12);

INSERT INTO Bands (band_id, name, genre) VALUES
(1, 'Midnight Static',      'Rock'),
(2, 'Blue Campus',          'Jazz'),
(3, 'Echo Lab',             'Electronic'),
(4, 'The Late Submissions', 'Indie');

INSERT INTO Venues (venue_id, name, location, capacity) VALUES
(1, 'Main Hall',         'Campus Center, Ground Floor', 400),
(2, 'Student Cafe Stage','Cafe Area, Building B',       150),
(3, 'Amphitheater',      'Central Lawn',                600),
(4, 'Rehearsal Room B1', 'Dorm Block, Basement',         30);

INSERT INTO Concerts (concert_id, name, concert_date, venue_id) VALUES
(1, 'Autumn Kickoff',            '2026-10-15', 1),
(2, 'Unplugged Night',           '2026-11-12', 2),
(3, 'Winter Jam',                '2026-12-18', 3),
(4, 'Freshers Welcome Concert',  '2025-10-20', 1),
(5, 'Spring Fest Preview',       '2027-04-10', 3);

INSERT INTO Songs (song_id, title, artist) VALUES
(1,  'Seven Nation Army',   'The White Stripes'),
(2,  'Take Five',           'Dave Brubeck Quartet'),
(3,  'Come Together',       'The Beatles'),
(4,  'Fly Me to the Moon',  'Frank Sinatra'),
(5,  'Do I Wanna Know?',    'Arctic Monkeys'),
(6,  'Get Lucky',           'Daft Punk'),
(7,  'Mr. Brightside',      'The Killers'),
(8,  'Blackbird',           'The Beatles'),
(9,  'Autumn Leaves',       'Joseph Kosma'),
(10, 'Around the World',    'Daft Punk');

INSERT INTO Rehearsal_Holds (rehearsal_no, band_id, rehearsal_date, duration, venue_id) VALUES
(1, 1, '2026-10-01', 120, 4),
(2, 1, '2026-10-08',  90, 4),
(1, 2, '2026-10-03',  60, 2),
(2, 2, '2026-11-05',  90, 2),
(1, 3, '2026-10-05', 150, 4),
(1, 4, '2026-10-06',  90, 4);

INSERT INTO Plays_In (student_id, band_id, role) VALUES
(@id_mete, 1, 'Guitarist'),
(@id_deniz, 1, 'Drummer'),
(@id_can, 1, 'Bassist'),
(@id_zeynep, 2, 'Vocalist'),
(@id_elif, 2, 'Pianist'),
(@id_mert, 2, 'Saxophonist'),
(@id_can, 3, 'Producer'),
(@id_burak, 3, 'Synth Player'),
(@id_metin, 4, 'Guitarist'),
(@id_ekin, 4, 'Vocalist'),
(@id_selin, 4, 'Drummer');

INSERT INTO Performs (band_id, concert_id, program_order, set_length) VALUES
(1, 1, 1, 30),
(2, 1, 2, 40),
(3, 1, 3, 25),
(2, 2, 1, 45),
(4, 2, 2, 35),
(1, 3, 1, 40),
(3, 3, 2, 35),
(1, 4, 1, 30),
(4, 4, 2, 30),
(3, 4, 3, 20);

-- (band_id, concert_id, song_id): every pair exists in Performs
INSERT INTO Played (band_id, concert_id, song_id) VALUES
(1, 1, 1), (1, 1, 5),
(2, 1, 2), (2, 1, 4),
(3, 1, 6), (3, 1, 10),
(2, 2, 9), (2, 2, 8),
(4, 2, 7), (4, 2, 3),
(1, 4, 1), (1, 4, 3),
(4, 4, 7),
(3, 4, 6);

INSERT INTO Organizes (student_id, concert_id, task) VALUES
(@id_mete, 1, 'Sound'),
(@id_metin, 1, 'Ticketing'),
(@id_ekin, 1, 'Stage'),
(@id_burak, 2, 'Ticketing'),
(@id_selin, 2, 'Promotion'),
(@id_mete, 3, 'Sound'),
(@id_ekin, 3, 'Promotion'),
(@id_deniz, 4, 'Stage');

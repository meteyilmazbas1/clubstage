-- Sample data for ClubStage (all names/emails besides the group members are fictional).
USE clubstage;

INSERT INTO Members (student_id, name, email, department, join_date) VALUES
('34349', 'Mete Yılmazbaş',     'mete.y@example.edu',     'Computer Engineering',   '2024-10-02'),
('34541', 'Metin Caner Aydın',  'metin.a@example.edu',    'Computer Engineering',   '2024-10-02'),
('34433', 'Ekin Yücesan',       'ekin.y@example.edu',     'Computer Engineering',   '2024-10-09'),
('34102', 'Deniz Kaya',         'deniz.k@example.edu',    'Industrial Engineering', '2024-09-25'),
('34215', 'Zeynep Arslan',      'zeynep.a@example.edu',   'Molecular Biology',      '2024-10-11'),
('34288', 'Can Demir',          'can.d@example.edu',      'Electronics Engineering','2024-10-15'),
('34367', 'Elif Şahin',         'elif.s@example.edu',     'Visual Arts',            '2024-11-03'),
('34410', 'Burak Öztürk',       'burak.o@example.edu',    'Management',             '2024-11-20'),
('34502', 'Selin Aksoy',        'selin.a@example.edu',    'Psychology',             '2025-02-10'),
('34120', 'Mert Çelik',         'mert.c@example.edu',     'Mechatronics',           '2025-02-17');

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
(1,  '2026-09-20', '2026-10-04', '2026-10-03', '34102', 1),
(2,  '2026-10-05', '2026-10-19', '2026-10-18', '34215', 2),
(3,  '2026-12-05', '2026-12-19', NULL,         '34288', 3),
(4,  '2026-11-25', '2026-12-09', NULL,         '34367', 5),
(5,  '2026-12-01', '2026-12-22', NULL,         '34410', 7),
(6,  '2026-10-20', '2026-11-03', '2026-11-02', '34502', 1),
(7,  '2026-11-10', '2026-11-24', '2026-11-24', '34120', 6),
(8,  '2026-11-01', '2026-11-15', '2026-11-14', '34349', 2),
(9,  '2026-12-10', '2027-01-10', NULL,         '34215', 11),
(10, '2026-12-01', '2026-12-08', NULL,         '34120', 6),
(11, '2026-09-01', '2026-09-15', '2026-09-14', '34433', 4),
(12, '2026-12-12', '2027-01-12', NULL,         '34541', 2),
(13, '2026-10-01', '2026-10-15', '2026-10-20', '34367', 9),
(14, '2026-12-15', '2027-01-05', NULL,         '34102', 8),
(15, '2026-11-02', '2026-11-16', '2026-11-30', '34288', 12);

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
('34349', 1, 'Guitarist'),
('34102', 1, 'Drummer'),
('34288', 1, 'Bassist'),
('34215', 2, 'Vocalist'),
('34367', 2, 'Pianist'),
('34120', 2, 'Saxophonist'),
('34288', 3, 'Producer'),
('34410', 3, 'Synth Player'),
('34541', 4, 'Guitarist'),
('34433', 4, 'Vocalist'),
('34502', 4, 'Drummer');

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
('34349', 1, 'Sound'),
('34541', 1, 'Ticketing'),
('34433', 1, 'Stage'),
('34410', 2, 'Ticketing'),
('34502', 2, 'Promotion'),
('34349', 3, 'Sound'),
('34433', 3, 'Promotion'),
('34102', 4, 'Stage');

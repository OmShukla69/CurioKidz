import sqlite3

conn = sqlite3.connect("curiokidz.db")
cursor = conn.cursor()

data = [
    ("physics_friction",
     "Friction is a force that opposes motion when two surfaces touch.",
     "Example: Rubbing your hands creates heat because of friction.",
     "https://www.youtube.com/watch?v=OEbvfqI5ZKA"),

    ("physics_gravity",
     "Gravity is the force that pulls objects toward Earth.",
     "Example: Apples fall down due to gravity.",
     "https://www.youtube.com/watch?v=ljRlB6TuMOU"),

    ("bio_photosynthesis",
     "Photosynthesis is the process by which plants make food using sunlight.",
     "Example: Plants make glucose in their leaves.",
     "https://www.youtube.com/watch?v=0UzMaoaXKaM"),

    ("chem_atom",
     "An atom is the smallest unit of matter.",
     "Example: Hydrogen atom is the lightest atom.",
     "https://www.youtube.com/watch?v=FSyAehMdpyI"),

    ("chem_molecule",
     "A molecule is made of two or more atoms bonded together.",
     "Example: Water (H₂O) is a molecule.",
     "https://www.youtube.com/watch?v=8z2piGp1Icc"),

    ("math_addition",
     "Addition means combining two or more numbers to get a total.",
     "Example: 4 + 3 = 7",
     ""),

    ("math_subtraction",
     "Subtraction means taking one number away from another.",
     "Example: 9 - 5 = 4",
     "")
]

cursor.executemany("""
INSERT OR REPLACE INTO content (topic, explanation, example, videolink)
VALUES (?, ?, ?, ?)
""", data)

conn.commit()
conn.close()

print("Content inserted successfully!")

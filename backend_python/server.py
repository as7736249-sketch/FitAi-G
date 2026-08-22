#!/usr/bin/env python3
"""
FitForge AI local backend - Python standard-library server.
Run from the fitai folder:
    python backend_python/server.py
Open:
    http://localhost:8000
"""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import json, sqlite3, os, time, math, random, hashlib, secrets, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DB = os.path.join(ROOT, 'data', 'fitforge.sqlite3')
os.makedirs(os.path.dirname(DB), exist_ok=True)

ACTIVITY = {'Sedentary':1.2, 'Moderate':1.55, 'Active':1.75, 'Athlete':1.95}

APP_VERSION = 'free-stable-v5'

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac('sha256', str(password).encode(), salt.encode(), 120000).hex()
    return f'pbkdf2_sha256${salt}${digest}'

def verify_password(password, stored):
    stored = stored or ''
    if stored.startswith('pbkdf2_sha256$'):
        try:
            _, salt, digest = stored.split('$', 2)
            return hash_password(password, salt).split('$', 2)[2] == digest
        except Exception:
            return False
    # Backward compatibility for old demo plaintext passwords.
    return str(password) == stored

def valid_email(email):
    return bool(re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email or ''))

def init_db():
    con = sqlite3.connect(DB)
    con.execute('''CREATE TABLE IF NOT EXISTS progress(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT,
        metric TEXT,
        value REAL,
        note TEXT,
        created_at INTEGER
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS plans(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT,
        payload TEXT,
        created_at INTEGER
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS exercise_videos(
        video_key TEXT PRIMARY KEY,
        youtube_url TEXT NOT NULL,
        updated_at INTEGER
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS foods(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, calories REAL, protein REAL, carbs REAL, fat REAL, serving TEXT
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS meals(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT, food_name TEXT, calories REAL, protein REAL, created_at INTEGER
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS workout_logs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT, exercise TEXT, sets INTEGER, reps INTEGER, weight REAL, rpe REAL, created_at INTEGER
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS measurements(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT, waist REAL, chest REAL, arms REAL, created_at INTEGER
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS reminders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT, reminder_type TEXT, message TEXT, created_at INTEGER
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS achievements(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT, badge TEXT, xp INTEGER, created_at INTEGER
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS weekly_reports(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT, report TEXT, created_at INTEGER
    )''')
    con.execute('''CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        role TEXT,
        created_at INTEGER
    )''')
    foods=[('Eggs',155,13,1,11,'100g'),('Paneer',265,18,6,20,'100g'),('Chicken Breast',165,31,0,4,'100g'),('Rice Cooked',130,2.7,28,0.3,'100g'),('Roti',120,3.5,22,3,'1 medium'),('Dal',116,9,20,0.4,'100g'),('Soy Chunks',345,52,33,0.5,'100g dry'),('Milk',60,3.2,5,3.3,'100ml'),('Greek Yogurt',59,10,3.6,0.4,'100g'),('Banana',89,1.1,23,0.3,'100g'),('Oats',389,17,66,7,'100g'),('Peanut Butter',588,25,20,50,'100g'),('Tofu',76,8,2,4.8,'100g'),('Lentils',116,9,20,0.4,'100g'),('Fish',206,22,0,12,'100g')]
    existing={r[0] for r in con.execute('SELECT name FROM foods').fetchall()}
    missing=[f for f in foods if f[0] not in existing]
    if missing:
        con.executemany('INSERT INTO foods(name,calories,protein,carbs,fat,serving) VALUES(?,?,?,?,?,?)', missing)
    for name,email,password,role in [('Admin','admin@fitforge.ai','admin123','admin'),('Demo User','user@fitforge.ai','user123','user')]:
        try:
            con.execute('INSERT INTO users(name,email,password,role,created_at) VALUES(?,?,?,?,?)', (name,email,hash_password(password),role,int(time.time())))
        except sqlite3.IntegrityError:
            pass
    con.commit(); con.close()


def export_db_json():
    init_db()
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    tables = ['users','plans','progress','exercise_videos','foods','meals','workout_logs','measurements','reminders','achievements','weekly_reports']
    data = {'app': 'FitForge AI', 'backup_version': 1, 'created_at': int(time.time()), 'tables': {}}
    for table in tables:
        try:
            rows = con.execute(f'SELECT * FROM {table}').fetchall()
            data['tables'][table] = [dict(r) for r in rows]
        except Exception as e:
            data['tables'][table] = {'error': str(e)}
    con.close()
    return data

def bmr(u):
    return round((10*float(u.get('weight',70)))+(6.25*float(u.get('height',170)))-(5*float(u.get('age',25)))+(-161 if u.get('gender')=='Female' else 5))

def macros(u):
    goal = u.get('goal','General Fitness')
    maintenance = bmr(u) * ACTIVITY.get(u.get('activity','Moderate'), 1.55)
    delta = 0
    if any(x in goal for x in ['Bulking','Weight Gain']): delta = 350
    if any(x in goal for x in ['Cutting','Weight Loss']): delta = -450
    if 'Recomposition' in goal: delta = -100
    if any(x in goal for x in ['Endurance','Athletic']): delta = 150
    calories = max(1300, round(maintenance + delta))
    protein = round(float(u.get('weight',70)) * (2.0 if any(x in goal for x in ['Bulking','Strength','Recomposition','Cutting','Weight Loss']) else 1.6))
    fat = round((calories*.25)/9)
    carbs = round((calories-(protein*4)-(fat*9))/4)
    return {'maintenance': round(maintenance), 'calories': calories, 'protein': protein, 'fat': fat, 'carbs': carbs}

def workout_for(u):
    ex, loc, goal = u.get('experience','Beginner'), u.get('location','Commercial Gym'), u.get('goal','General Fitness')
    rest = '2-3 min' if 'Strength' in goal else ('30-60 sec' if any(x in goal for x in ['Cutting','Weight Loss','Endurance']) else '60-90 sec')
    beginner = ' Keep load light, learn form and stop 2 reps before failure.' if ex == 'Beginner' else ''
    if loc == 'Commercial Gym':
        if any(x in goal for x in ['Bulking','Weight Gain']):
            days=[['Chest + Triceps Hypertrophy','Bench Press 4x6-8, Incline DB Press 3x8-12, Cable Fly 3x12-15, Triceps Pushdown 3x10-15'],['Back + Biceps Thickness','Lat Pulldown 4x8-12, Seated Row 4x8-12, One-arm DB Row 3x10, Biceps Curl 3x10-15'],['Legs Muscle Gain','Squat 4x6-10, Leg Press 3x10-15, Romanian Deadlift 3x8-12, Lunges 2x12, Calf Raise 4x12-20'],['Shoulders + Arms','Overhead Press 4x6-10, Lateral Raise 4x12-20, Face Pull 3x15, Curls 3x12, Triceps Extension 3x12'],['Full Body Pump','Incline Press 3x10, Row 3x10, Leg Press 3x12, Lateral Raise 3x15, Plank 3x45 sec']]
        elif any(x in goal for x in ['Cutting','Weight Loss']):
            days=[['Upper Strength Retention','Bench Press 3x5-8, Row 3x8-10, Lat Pulldown 3x10, Lateral Raise 3x15, 15 min incline walk'],['Lower + Conditioning','Squat 3x6-8, Romanian Deadlift 3x8, Lunges 3x12, Calf Raise 3x15, Bike intervals 10 min'],['Metabolic Full Body','Leg Press 3x12, DB Press 3x12, Seated Row 3x12, Kettlebell Swing 4x15, Plank 3x60 sec'],['Push/Pull Circuit','Push-ups 4xAMRAP, Cable Row 4x12, Face Pull 3x15, Triceps Pushdown 3x15, Biceps Curl 3x15'],['Cardio + Core','Treadmill 30 min zone 2, Mountain Climbers 4x30 sec, Hanging Knee Raise 3x12, Side Plank 3x30 sec']]
        elif 'Strength' in goal:
            days=[['Squat Strength','Back Squat 5x3-5, Pause Squat 3x3, Leg Press 3x8, Plank 3x60 sec'],['Bench Strength','Bench Press 5x3-5, Incline DB Press 3x8, Row 4x8, Triceps Pushdown 3x12'],['Deadlift Strength','Deadlift 4x3-5, Romanian Deadlift 3x6, Lat Pulldown 4x8, Farmer Carry 4x30m'],['Overhead Press Strength','Overhead Press 5x3-5, Pull-ups 4xAMRAP, Lateral Raise 3x15, Face Pull 3x15'],['Technique + Speed','Speed Squat 6x2, Speed Bench 6x2, Core, Mobility']]
        elif 'Endurance' in goal:
            days=[['Full Body Endurance','Goblet Squat 3x15, Push-ups 3xAMRAP, Row 3x15, Plank 3x60 sec, Zone 2 cardio 25 min'],['Intervals','Bike/Run intervals 8x1 min hard, 1 min easy, Mobility 15 min'],['Lower Endurance','Leg Press 4x15, Lunges 3x15, Step-ups 3x12, Calves 4x20'],['Upper Endurance','DB Press 3x15, Lat Pulldown 3x15, Lateral Raise 3x20, Battle Rope 8 rounds'],['Long Cardio + Core','Zone 2 cardio 40-60 min, Dead Bug, Side Plank, Stretching']]
        elif 'Athletic' in goal:
            days=[['Power + Speed','Box Jump 5x3, Squat 4x5, Bench Press 4x5, Sled Push 6 rounds'],['Agility + Upper','Agility ladder 15 min, Pull-ups 4xAMRAP, Overhead Press 4x6, Medicine Ball Slam 5x5'],['Lower Power','Deadlift 4x4, Jump Squat 4x5, Lunges 3x10, Farmer Carry 4x30m'],['Conditioning','Shuttle Runs 10 rounds, Kettlebell Swing 4x15, Burpees 4x10, Core'],['Mobility + Recovery','Zone 2 25 min, hips/ankles/shoulders mobility, light core']]
        else:
            days=[['Full Body A','Squat 3x8, Bench Press 3x8, Row 3x10, Plank 3x45 sec'],['Cardio + Mobility','Incline Walk 25 min, Stretching, Dead Bug, Side Plank'],['Full Body B','Deadlift 3x5, Overhead Press 3x8, Lat Pulldown 3x10, Lunges 2x12'],['Upper/Lower Mix','Leg Press 3x12, DB Press 3x10, Seated Row 3x12, Lateral Raise 3x15'],['Conditioning','Bike 20 min, Burpees 3x10, Mountain Climbers 3x30 sec']]
    elif loc == 'Home Gym':
        eq = ', '.join(u.get('equipment') or ['Dumbbells'])
        if any(x in goal for x in ['Bulking','Weight Gain']):
            days=[['DB Upper Hypertrophy',f'DB Press 4x8-12, DB Row 4x10, DB Shoulder Press 3x10, Band Pull Apart 3x20 ({eq})'],['DB Lower Hypertrophy','Goblet Squat 4x10-15, DB RDL 4x8-12, Bulgarian Split Squat 3x10, Calf Raise 4x15'],['Pull + Arms','Pull-ups/Band Rows 4xAMRAP, DB Curl 3x12, Band Face Pull 3x15, Plank 3x60 sec'],['Push Volume','Push-ups 4xAMRAP, DB Floor Press 3x12, Lateral Raise 4x15, Triceps Band 3x15'],['Full Body Pump','DB Thrusters 4x10, DB Row 4x10, Lunges 3x12, Farmer Carry 4 rounds']]
        elif any(x in goal for x in ['Cutting','Weight Loss']):
            days=[['Home HIIT A','DB Thrusters 4x12, Mountain Climbers 4x30 sec, Push-ups 4xAMRAP, Plank 3x60 sec'],['Lower Burn','Goblet Squat 4x15, Lunges 4x12, Glute Bridge 4x15, Jump Rope/High Knees 10 min'],['Upper Circuit','DB Row 4x15, DB Press 4x12, Band Pull Apart 4x20, Burpees 4x10'],['Core + Cardio','Plank, Side Plank, Dead Bug, Mountain Climbers, 25 min brisk walk'],['Full Body Conditioning','DB Swing/Deadlift 4x15, Push-ups 4xAMRAP, Squats 4x20, Farmer Carry']]
        else:
            days=[['Upper Strength',f'DB Press, DB Row, Band Pull Apart, Push-ups ({eq})'],['Lower Strength','Goblet Squat, DB RDL, Lunges, Calf Raise'],['Pull + Core','Pull-ups/Band Rows, Curls, Planks, Dead Bugs'],['Push Hypertrophy','DB Shoulder Press, Incline Push-ups, Lateral Raise, Triceps Band'],['Full Body Metabolic','DB Thrusters, Split Squats, Rows, Farmer Carry']]
    else:
        if any(x in goal for x in ['Bulking','Weight Gain']):
            days=[['Bodyweight Muscle Push','Tempo Push-ups 5x8-15, Pike Push-ups 4x8-12, Chair Dips 3x10-15, Plank 3x60 sec'],['Leg Muscle','Slow Squats 5x15-25, Bulgarian Split Squat 4x10, Glute Bridge 4x20, Wall Sit 3x60 sec'],['Pull Substitute + Core','Towel Rows 4x12, Superman 4x15, Reverse Snow Angels 3x15, Hollow Hold 3x30 sec'],['Full Body Volume','Push-ups 4xAMRAP, Lunges 4x15, Squats 4x20, Mountain Climbers 4x30 sec'],['Progression Day','Harder push-up variation, Jump Squats, Single-leg Glute Bridge, Side Plank']]
        elif any(x in goal for x in ['Cutting','Weight Loss']):
            days=[['Fat Loss HIIT','Burpees 5x10, Mountain Climbers 5x30 sec, Squats 5x20, Plank 3x60 sec'],['Low Impact Burn','Step-ups 4x15, Glute Bridge 4x20, Incline Push-ups 4xAMRAP, Fast Walk 30 min'],['Core + Cardio','Plank 4x45 sec, Dead Bug 4x12, High Knees 6x30 sec, Jumping Jacks 5x40 sec'],['Leg Conditioning','Lunges 4x15, Jump Squats 4x12, Wall Sit 4x45 sec, Calf Raise 4x20'],['Full Body Sweat','Push-ups, Squats, Burpees, Mountain Climbers, Side Plank circuit']]
        else:
            days=[['Bodyweight Push','Push-ups, Pike Push-ups, Chair Dips, Plank Shoulder Taps'],['Lower Body','Squats, Lunges, Glute Bridges, Wall Sit, Calf Raises'],['Core + Conditioning','Planks, Mountain Climbers, Burpees, Hollow Hold'],['Athletic HIIT','Jump Squats, High Knees, Skaters, Bear Crawl'],['Full Body Progression','Tempo Push-ups, Bulgarian Split Squats, Burpees, Side Planks']]
    if u.get('injury'):
        days.append(['Injury-Safe Mobility', f'10-15 min pain-free mobility for: {u.get("injury")}. Avoid sharp pain and reduce load.'])
    progression = {'Beginner':'Add 1-2 reps per set weekly. Focus on form first.', 'Intermediate':'When you hit the top rep range for all sets, add 2.5-5% load or harder variation.'}.get(ex, 'Use 3 hard weeks + 1 deload week. Track RPE, volume and recovery.')
    return {'rest': rest, 'days': [[a, b + beginner] for a,b in days], 'progression': progression, 'session': u.get('session','45 minutes'), 'timePref': u.get('timePref','Flexible')}

def meals(u, m):
    goal, food, budget = u.get('goal','General Fitness'), u.get('food','Indian Diet'), u.get('budget','Medium')
    templates = {
        'Vegetarian': {'protein':'paneer, curd, dal, soy chunks, tofu','bulk':['Paneer paratha + curd + banana','Rajma rice + salad + curd','Paneer tikka + roti + vegetables','Milk, peanuts, soy chunks chaat','Banana + coffee','Paneer/soy chunks + rice'],'cut':['Moong dal chilla + curd','Dal + 2 roti + salad + paneer/tofu','Tofu/paneer salad bowl + soup','Greek yogurt/curd + fruit','Black coffee + banana','Low-fat paneer/tofu + vegetables'],'normal':['Oats + milk + fruit','Dal rice/roti + salad','Paneer/tofu + roti + vegetables','Roasted chana + curd','Banana + water','Milk + paneer/soy']},
        'Non-Vegetarian': {'protein':'eggs, chicken breast, fish, milk, Greek yogurt','bulk':['4 eggs + oats + banana','Chicken rice bowl + vegetables','Fish/chicken + roti/rice + salad','Greek yogurt + nuts + fruit','Banana + coffee','Chicken/eggs + rice'],'cut':['Egg whites omelette + oats','Grilled chicken salad + rice portion','Fish/chicken + vegetables + 1-2 roti','Greek yogurt + fruit','Coffee + banana','Lean chicken/eggs + vegetables'],'normal':['Eggs + toast/oats','Chicken curry + rice/roti + salad','Fish/chicken + vegetables','Milk/Greek yogurt + nuts','Banana + water','Eggs/chicken + carbs']},
        'Vegan': {'protein':'soy chunks, tofu, lentils, beans, chickpeas','bulk':['Oats + soy milk + peanut butter + banana','Chickpea rice bowl + tofu','Tofu stir-fry + quinoa/roti','Soy chunks chaat + peanuts','Dates + black coffee','Soy chunks/tofu + rice'],'cut':['Tofu scramble + fruit','Lentil salad + small rice portion','Tofu soup + vegetables + roti','Roasted chana + fruit','Black coffee + banana','Tofu/soy chunks + vegetables'],'normal':['Oats + soy milk + fruit','Dal rice + salad','Tofu/beans + roti + vegetables','Peanuts/chana + fruit','Banana + water','Soy/tofu meal']},
        'Indian Diet': {'protein':'eggs/paneer/chicken/dal/curd depending preference','bulk':['Poha + eggs/paneer + banana','Chicken/paneer rice + dal + salad','Roti + chicken/paneer sabzi + curd','Milk + peanuts + roasted chana','Banana + coffee','Eggs/paneer/chicken + rice'],'cut':['Besan chilla + curd','Dal + salad + chicken/paneer + controlled rice','Tandoori chicken/paneer + vegetables','Curd + fruit','Coffee + banana','Lean protein + vegetables'],'normal':['Oats/poha + protein','Dal roti/rice + salad','Protein sabzi + roti + curd','Chana/curd/fruit','Banana + water','Milk + protein meal']},
        'Pakistani Diet': {'protein':'eggs, chicken, fish, dal, yogurt, paneer','bulk':['Paratha + eggs + yogurt','Chicken biryani style rice bowl + salad','Chicken karahi + roti + raita','Milk + dates + nuts','Banana + tea/coffee','Eggs/chicken + rice'],'cut':['Omelette + yogurt','Chicken tikka + salad + small roti','Fish/chicken + sabzi','Yogurt + fruit','Coffee + banana','Chicken/eggs + vegetables'],'normal':['Eggs + roti + yogurt','Dal/chicken + rice + salad','Chicken/fish + roti + sabzi','Milk/fruit/nuts','Banana + water','Yogurt + protein']},
        'Western Diet': {'protein':'eggs, chicken, turkey, tuna, Greek yogurt, tofu','bulk':['Oats + Greek yogurt + banana','Chicken pasta/rice bowl','Turkey/chicken sandwich + potatoes','Greek yogurt + granola + nuts','Banana + coffee','Chicken/tuna + rice'],'cut':['Egg white omelette + berries','Chicken salad + sweet potato','Tuna/chicken + vegetables','Greek yogurt + fruit','Coffee + banana','Lean protein + vegetables'],'normal':['Eggs + toast + fruit','Chicken bowl + vegetables','Lean protein + potatoes/rice','Greek yogurt + nuts','Banana + water','Protein + carbs']}
    }
    key = food if food in templates else 'Indian Diet'
    mode = 'bulk' if any(x in goal for x in ['Bulking','Weight Gain']) else ('cut' if any(x in goal for x in ['Cutting','Weight Loss']) else 'normal')
    arr = templates[key][mode]
    snack = 'Budget option: milk/curd, peanuts, roasted chana, eggs/soy chunks if allowed' if budget == 'Low' else arr[3]
    return {'protein': templates[key]['protein'], 'meals': [['Breakfast', arr[0]], ['Lunch', arr[1]], ['Dinner', arr[2]], ['Snacks', snack], ['Pre-Workout', arr[4]], ['Post-Workout', f'{arr[5]}. If no whey: eggs, paneer, chicken breast, soy chunks, milk, Greek yogurt, lentils or tofu.']]}

def build_plan(u):
    m = macros(u); w = workout_for(u); d = meals(u, m)
    weight = []
    for i in range(6, -1, -1):
        weight.append({'day': ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][(int(time.time()/86400)-i)%7], 'value': round(float(u.get('weight',70)) + random.uniform(-0.9,0.9), 1)})
    return {'user': u, 'macros': m, 'workout': w, 'diet': d, 'progress': {'weight': weight, 'water': 2.1, 'protein': 0, 'calories': 0, 'sleep': 7.2, 'steps': 6800, 'photos': [], 'measurements': []}, 'media': [], 'backend': 'python', 'planVersion': 'goal-specific-v4'}

def chat(q, state):
    ql = (q or '').lower()
    state = state or {}
    u = state.get('user', {}) or {}
    goal = u.get('goal', 'General Fitness')
    food = u.get('food', 'Indian Diet')
    loc = u.get('location', 'Commercial Gym')
    exp = u.get('experience', 'Beginner')
    m = state.get('macros') or macros(u or {})

    def goal_type():
        if any(x in goal for x in ['Bulking','Weight Gain']): return 'bulk'
        if any(x in goal for x in ['Cutting','Weight Loss']): return 'cut'
        if 'Strength' in goal: return 'strength'
        if 'Endurance' in goal: return 'endurance'
        if 'Recomposition' in goal: return 'recomp'
        return 'general'

    g = goal_type()
    workout = (state.get('workout') or {})
    diet = (state.get('diet') or {})
    days = workout.get('days') or []
    today_index = int(time.time() / 86400) % max(1, len(days)) if days else 0
    today_workout = days[today_index] if days else ['Workout', 'Generate a plan first to see your workout.']
    meals = diet.get('meals') or []
    today_meals = '\n'.join([f"{x[0]}: {x[1]}" for x in meals[:4]]) if meals else 'Generate a diet plan first.'

    wants_today_plan = (
        (any(x in ql for x in ['today','aaj','aj']) and any(x in ql for x in ['plan','routine','workout','diet','schedule']))
        or ('what' in ql and 'plan' in ql)
        or ('my plan' in ql)
        or ('mera plan' in ql)
        or ('plan for today' in ql)
    )
    if wants_today_plan:
        reply = (f"Here is your plan for today, {u.get('name','Athlete')}:\n\n"
                 f"🏋️ Workout: {today_workout[0]}\n{today_workout[1]}\nRest: {workout.get('rest','60-90 sec')}\n\n"
                 f"🥗 Diet target: {m.get('calories')} kcal, {m.get('protein')}g protein, {m.get('carbs')}g carbs, {m.get('fat')}g fat.\n{today_meals}\n\n"
                 f"✅ Focus today: finish your workout, hit protein, drink 2.5-3.5L water, and sleep 7.5+ hours.")
        return {'intent':'today_plan','reply':reply}

    if any(x in ql for x in ['diet','meal','calorie','macro','food']):
        if g == 'bulk':
            reply = f"For {goal}, use a controlled surplus: {m['calories']} kcal, {m['protein']}g protein, high carbs around training. Best {food} focus: calorie-dense whole foods plus protein each meal."
        elif g == 'cut':
            reply = f"For {goal}, keep calories at {m['calories']} and protein high at {m['protein']}g. Use lean protein, vegetables, controlled carbs, and avoid liquid calories."
        elif g == 'strength':
            reply = f"For strength, eat near maintenance/slight surplus: {m['calories']} kcal and {m['protein']}g protein. Put carbs before heavy squat/bench/deadlift days."
        else:
            reply = f"Your target is {m['calories']} kcal: protein {m['protein']}g, carbs {m['carbs']}g, fat {m['fat']}g. Choose foods matching {food}."
        return {'intent':'diet','reply':reply}

    if any(x in ql for x in ['workout','exercise','training','routine']):
        if g == 'bulk': reply = f"Your {loc} bulking routine should prioritize hypertrophy: 8-15 reps, controlled tempo, 10-20 hard sets per muscle weekly, and progressive overload."
        elif g == 'cut': reply = f"Your {loc} cutting routine should maintain strength with compounds, add conditioning, and keep rest shorter. Do not turn every set into cardio."
        elif g == 'strength': reply = f"Your strength routine should focus on squat, bench, deadlift and overhead press in 3-5 rep ranges with 2-3 min rest and weekly load progression."
        elif g == 'endurance': reply = f"Your endurance plan should combine zone-2 cardio, intervals, full-body muscular endurance and mobility. Increase weekly volume gradually."
        else: reply = f"Your {goal} routine for {loc} and {exp} level should balance strength, conditioning, mobility and recovery."
        return {'intent':'workout','reply':reply}

    if 'swap' in ql:
        if 'squat' in ql or 'knee' in ql: return {'intent':'swap','reply':'Swap squats with box squats, leg press partial range, step-ups or glute bridges. Avoid painful depth.'}
        if 'whey' in ql or 'protein' in ql: return {'intent':'swap','reply':'No whey needed: use eggs, paneer, chicken breast, soy chunks, milk, Greek yogurt, lentils or tofu.'}
        if 'bench' in ql or 'shoulder' in ql: return {'intent':'swap','reply':'Swap bench/dips with dumbbell press, machine press, push-up plus, cable press or landmine press if shoulders hurt.'}
        return {'intent':'swap','reply':'Tell me the exact exercise or meal to swap and I will give goal-specific alternatives.'}

    if any(x in ql for x in ['water','hydration']):
        return {'intent':'water','reply':f"For {u.get('weight',70)}kg, aim around {round(float(u.get('weight',70))*35/1000,1)}L/day. Add more if sweating or training in heat."}
    if any(x in ql for x in ['sleep','recovery','sore','tired']):
        return {'intent':'recovery','reply':'If soreness is high, reduce volume by 20-30% today, keep protein high, hydrate, and sleep 7.5-9 hours. Recovery drives progress.'}
    if any(x in ql for x in ['motivate','lazy','discipline']):
        return {'intent':'motivation','reply':'Do the first 5 minutes only. Once you start, momentum takes over. Today’s win is one workout, one protein meal, one walk.'}
    if any(x in ql for x in ['timeline','duration','how long']):
        weeks = 24 if g == 'bulk' else 16 if g in ['cut','strength'] else 36 if g == 'recomp' else 12
        return {'intent':'timeline','reply':f"For {goal}, a realistic first cycle is about {weeks} weeks. Use 3 hard weeks + 1 deload/review week."}
    if any(x in ql for x in ['photo','video','youtube','gallery']):
        return {'intent':'media','reply':'Open the Workout tab to see YouTube videos for each exercise, or Photos/Videos to upload your own progress photos and workout clips.'}
    if 'plan' in ql or 'routine' in ql or 'schedule' in ql:
        reply = (f"Your current plan is for {goal}. Today: {today_workout[0]} - {today_workout[1]}. "
                 f"Diet target: {m.get('calories')} kcal and {m.get('protein')}g protein. Ask 'what is my plan for today' for full details.")
        return {'intent':'plan','reply': reply}
    return {'intent':'general','reply':f"I can give specific advice for your current goal: {goal}, food preference: {food}, training location: {loc}, level: {exp}. Ask me: 'what is my plan for today', 'diet advice', 'workout advice', or 'swap squats'."}

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        # Prevent stale frontend files during active development.
        if self.path.startswith('/api/') or self.path in ['/', '/index.html', '/service-worker.js', '/fitness-worker.js']:
            self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
            self.send_header('Pragma', 'no-cache')
        super().end_headers()
    def do_OPTIONS(self):
        self.send_response(204); self.end_headers()
    def read_json(self):
        length = int(self.headers.get('Content-Length', 0))
        return json.loads(self.rfile.read(length).decode('utf-8') or '{}')
    def send_json(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(code); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == '/api/health':
            self.send_json({'ok': True, 'backend': 'python', 'time': int(time.time()), 'cost_mode': 'free-local', 'paid_services_required': False, 'app_version': APP_VERSION}); return
        if parsed.path == '/api/backup':
            self.send_json(export_db_json()); return
        if parsed.path == '/api/foods':
            con = sqlite3.connect(DB); rows = con.execute('SELECT name,calories,protein,carbs,fat,serving FROM foods ORDER BY name').fetchall(); con.close()
            self.send_json({'foods':[{'name':r[0],'calories':r[1],'protein':r[2],'carbs':r[3],'fat':r[4],'serving':r[5]} for r in rows]}); return
        if parsed.path == '/api/users':
            con = sqlite3.connect(DB); rows = con.execute('SELECT name,email,role,created_at FROM users ORDER BY id DESC LIMIT 100').fetchall(); con.close()
            self.send_json({'users':[{'name':r[0],'email':r[1],'role':r[2],'created_at':r[3]} for r in rows]}); return
        if parsed.path == '/api/videos':
            con = sqlite3.connect(DB); rows = con.execute('SELECT video_key,youtube_url,updated_at FROM exercise_videos ORDER BY video_key').fetchall(); con.close()
            self.send_json({'videos': {r[0]: r[1] for r in rows}, 'items': [{'key':r[0], 'url':r[1], 'updated_at':r[2]} for r in rows]}); return
        if parsed.path == '/api/progress':
            q = parse_qs(parsed.query); name = (q.get('name') or ['Athlete'])[0]
            con = sqlite3.connect(DB); rows = con.execute('SELECT metric,value,note,created_at FROM progress WHERE user_name=? ORDER BY id DESC LIMIT 50', (name,)).fetchall(); con.close()
            self.send_json({'items':[{'metric':r[0], 'value':r[1], 'note':r[2], 'created_at':r[3]} for r in rows]}); return
        super().do_GET()
    def do_POST(self):
        parsed = urlparse(self.path)
        try:
            data = self.read_json()
            if parsed.path == '/api/signup':
                email=str(data.get('email','')).strip().lower(); password=str(data.get('password','')); name=str(data.get('name') or email); role=str(data.get('role') or 'user')
                if not valid_email(email) or len(password) < 4:
                    self.send_json({'ok': False, 'error': 'valid email and password min 4 chars required'}, 400); return
                if role not in ['user','admin']: role='user'
                try:
                    con=sqlite3.connect(DB); con.execute('INSERT INTO users(name,email,password,role,created_at) VALUES(?,?,?,?,?)',(name,email,hash_password(password),role,int(time.time()))); con.commit(); con.close()
                    self.send_json({'ok': True, 'user': {'name': name, 'email': email, 'role': role}}); return
                except sqlite3.IntegrityError:
                    self.send_json({'ok': False, 'error': 'account already exists'}, 409); return
            if parsed.path == '/api/login':
                email=str(data.get('email','')).strip().lower(); password=str(data.get('password',''))
                con=sqlite3.connect(DB); row=con.execute('SELECT id,name,email,role,password FROM users WHERE email=?',(email,)).fetchone()
                if not row or not verify_password(password, row[4]):
                    con.close(); self.send_json({'ok': False, 'error': 'invalid email or password'}, 401); return
                if not str(row[4]).startswith('pbkdf2_sha256$'):
                    con.execute('UPDATE users SET password=? WHERE id=?', (hash_password(password), row[0])); con.commit()
                con.close()
                self.send_json({'ok': True, 'user': {'name': row[1], 'email': row[2], 'role': row[3]}}); return
            if parsed.path == '/api/photo-coach':
                u=data.get('user') or {}; m=data.get('macros') or macros(u); note=str(data.get('note','')).strip(); goal=u.get('goal','General Fitness')
                bmi=round(float(u.get('weight',70))/((float(u.get('height',170))/100)**2),1)
                mode='muscle gain' if any(x in goal for x in ['Bulking','Weight Gain']) else ('fat loss' if any(x in goal for x in ['Cutting','Weight Loss']) else 'balanced recomposition')
                if bmi >= 27 and mode != 'muscle gain': focus='prioritize calorie control, high protein, daily steps, and full-body strength training.'
                elif bmi < 20 and mode != 'fat loss': focus='prioritize calorie surplus, compound lifts, and 3-5 protein-rich meals daily.'
                else: focus='prioritize progressive overload, protein consistency, vegetables, sleep, and weekly tracking.'
                rec=(f"Photo Coach Recommendation\n\n"
                     f"Estimated BMI from profile: {bmi}. Goal focus: {mode}.\n\n"
                     f"What to eat: aim for {m.get('calories')} kcal/day and {m.get('protein')}g protein/day. Use whole-food proteins matching your diet preference.\n\n"
                     f"Exercise plan: {focus}\n\n"
                     f"Best next step: follow your generated workout for 4 weeks, upload weekly photos, and adjust calories only if progress stalls.\n\n"
                     f"Your note: {note or 'No extra note added.'}\n\n"
                     f"Note: this prototype does not diagnose body composition from the image. Real image analysis can be added with a vision AI API.")
                self.send_json({'ok': True, 'recommendation': rec}); return
            if parsed.path == '/api/plan':
                plan = build_plan(data.get('user', data))
                con = sqlite3.connect(DB); con.execute('INSERT INTO plans(user_name,payload,created_at) VALUES(?,?,?)', (plan['user'].get('name','Athlete'), json.dumps(plan), int(time.time()))); con.commit(); con.close()
                self.send_json(plan); return
            if parsed.path == '/api/chat':
                self.send_json(chat(data.get('message',''), data.get('state') or {})); return
            if parsed.path == '/api/videos':
                key = str(data.get('key','')).strip(); url = str(data.get('url','')).strip()
                if not key or 'youtu' not in url:
                    self.send_json({'ok': False, 'error': 'valid key and YouTube URL required'}, 400); return
                con = sqlite3.connect(DB); con.execute('INSERT OR REPLACE INTO exercise_videos(video_key,youtube_url,updated_at) VALUES(?,?,?)', (key, url, int(time.time()))); con.commit(); con.close()
                self.send_json({'ok': True, 'key': key, 'url': url}); return
            if parsed.path == '/api/meals':
                con = sqlite3.connect(DB); con.execute('INSERT INTO meals(user_name,food_name,calories,protein,created_at) VALUES(?,?,?,?,?)', (data.get('name','Athlete'), data.get('food','Food'), float(data.get('calories',0)), float(data.get('protein',0)), int(time.time()))); con.commit(); con.close()
                self.send_json({'ok': True}); return
            if parsed.path == '/api/workout-log':
                con = sqlite3.connect(DB); con.execute('INSERT INTO workout_logs(user_name,exercise,sets,reps,weight,rpe,created_at) VALUES(?,?,?,?,?,?,?)', (data.get('name','Athlete'), data.get('exercise','Workout'), int(data.get('sets',0)), int(data.get('reps',0)), float(data.get('weight',0)), float(data.get('rpe',0)), int(time.time()))); con.commit(); con.close()
                self.send_json({'ok': True}); return
            if parsed.path == '/api/measurements':
                con = sqlite3.connect(DB); con.execute('INSERT INTO measurements(user_name,waist,chest,arms,created_at) VALUES(?,?,?,?,?)', (data.get('name','Athlete'), float(data.get('waist',0)), float(data.get('chest',0)), float(data.get('arms',0)), int(time.time()))); con.commit(); con.close()
                self.send_json({'ok': True}); return
            if parsed.path == '/api/report':
                report = data.get('report','') or 'Weekly report generated.'
                con = sqlite3.connect(DB); con.execute('INSERT INTO weekly_reports(user_name,report,created_at) VALUES(?,?,?)', (data.get('name','Athlete'), report, int(time.time()))); con.commit(); con.close()
                self.send_json({'ok': True, 'report': report}); return
            if parsed.path == '/api/progress':
                con = sqlite3.connect(DB); con.execute('INSERT INTO progress(user_name,metric,value,note,created_at) VALUES(?,?,?,?,?)', (data.get('name','Athlete'), data.get('metric','weight'), float(data.get('value',0)), data.get('note',''), int(time.time()))); con.commit(); con.close()
                self.send_json({'ok': True}); return
        except Exception as e:
            self.send_json({'ok': False, 'error': str(e)}, 500); return
        self.send_json({'error':'not found'}, 404)

if __name__ == '__main__':
    init_db()
    os.chdir(ROOT)
    print('FitForge AI Python backend running at http://localhost:8000')
    ThreadingHTTPServer(('0.0.0.0', 8000), Handler).serve_forever()

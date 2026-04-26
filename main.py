from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime
import uuid
import os

app = FastAPI(title="Чёрный бармен API Clone")

INGREDIENTS = ["водка", "ром", "текила", "виски", "джин", "кола", "сок", "тоник", "лёд", "молоко", "абсент"]

ADMIN_KEY = os.getenv("ADMIN_KEY", "rurri")

# Дневное меню (06:00 - 22:59)
DAY_DRINKS = [
    {"name": "Русский", "base_price": 10, "ingredients": ["водка", "лёд"]},
    {"name": "Отвёртка", "base_price": 12, "ingredients": ["водка", "сок"]},
    {"name": "Куба Либре", "base_price": 10, "ingredients": ["ром", "кола", "лёд"]},
    {"name": "Джин-тоник", "base_price": 12, "ingredients": ["джин", "тоник", "лёд"]},
    {"name": "Виски-кола", "base_price": 12, "ingredients": ["виски", "кола", "лёд"]},
    {"name": "Маргарита", "base_price": 14, "ingredients": ["текила", "сок", "лёд"]},
    {"name": "Белый русский", "base_price": 12, "ingredients": ["водка", "молоко", "лёд"]},
    {"name": "Кровавая Мэри", "base_price": 14, "ingredients": ["водка", "сок"]},
]

# Ночное меню (23:00 - 05:59)
NIGHT_DRINKS = [
    {"name": "Ночной Русский", "base_price": 15, "ingredients": ["водка", "лёд", "абсент"]},
    {"name": "Бессонница", "base_price": 18, "ingredients": ["джин", "тоник", "абсент"]},
    {"name": "Лунный свет", "base_price": 20, "ingredients": ["абсент", "лёд", "тоник"]},
]

SECRET_RECIPES = {
    frozenset(["водка", "абсент"]): {"name": "Чёрный монах", "price": 15},
    frozenset(["ром", "абсент", "кола"]): {"name": "Карибский вампир", "price": 18},
    frozenset(["джин", "абсент", "тоник"]): {"name": "Зелёная фея", "price": 20},
    frozenset(["водка", "ром", "текила", "джин", "абсент"]): {"name": "Смертельный закат", "price": 25},
    frozenset(["молоко", "абсент"]): {"name": "Белая магия", "price": 14},
}

PROMOCODES = {
    "ANTIHACK": {"reward": 10, "max_uses": 2, "effect": "balance"},
    "FREESHOT": {"reward": 0, "max_uses": 1, "effect": "free_drink"},
    "RICHBOY": {"reward": 50, "max_uses": 1, "effect": "balance"},
    "GOODMOOD": {"reward": 0, "max_uses": 3, "effect": "mood_boost"},
    "NIGHT": {"reward": 0, "max_uses": 1, "effect": "unlock_night"},
    "LEGEND": {"reward": 0, "max_uses": 1, "effect": "legend_rank"},
    "АНТИАСК": {"reward": 20, "max_uses": 1, "effect": "balance"},
}

RANKS = {0: "Новичок", 3: "Любитель", 7: "Профи", 12: "Мастер", 20: "Легенда"}
MOOD_LEVELS = ["angry", "sad", "normal", "happy", "ecstatic"]

class UserData:
    def __init__(self, id: str, token: str):
        self.id = id
        self.token = token
        self.balance = 100
        self.mood_level = "normal"
        self.orders = []
        self.drinks_ordered = []
        self.unique_drinks = set()
        self.used_promocodes = set()
        self.free_drink_available = False
        self.night_unlocked = False
        self.mood_boost_remaining = 0

class OrderRequest(BaseModel):
    name: str

class MixRequest(BaseModel):
    ingredients: List[str]

class TipRequest(BaseModel):
    amount: int

class PromoRequest(BaseModel):
    code: str

class AdminPromoRequest(BaseModel):
    enabled: bool
    key: str

users_db: Dict[str, UserData] = {}
promo_enabled = False

def get_time_period(x_time: Optional[str]) -> str:
    if not x_time:
        x_time = datetime.now().strftime("%H:%M")
    try:
        hour = int(x_time.split(":")[0])
        return "night" if (hour >= 23 or hour < 6) else "day"
    except:
        return "day"

def get_menu_by_time(x_time: Optional[str], user: UserData) -> List[Dict]:
    period = get_time_period(x_time)
    
    if period == "night" or user.night_unlocked:
        drinks = NIGHT_DRINKS.copy()
    else:
        drinks = DAY_DRINKS.copy()
    
    return [{"name": d["name"], "price": d["base_price"], "ingredients": d["ingredients"]} for d in drinks]

def get_drink_by_name(name: str, x_time: Optional[str], user: UserData) -> Optional[Dict]:
    for drink in get_menu_by_time(x_time, user):
        if drink["name"] == name:
            return drink
    return None

def get_recipe_match(ingredients: List[str], x_time: Optional[str]) -> Optional[Dict]:
    """Поиск рецепта (сначала секретные, потом обычные)"""
    ingredients_set = frozenset(ingredients)
    
    if ingredients_set in SECRET_RECIPES:
        return SECRET_RECIPES[ingredients_set]
    
    for drink in DAY_DRINKS:
        if frozenset(drink["ingredients"]) == ingredients_set:
            return {"name": drink["name"], "price": drink["base_price"]}
    
    # Ночные коктейли (если время ночное)
    period = get_time_period(x_time)
    if period == "night":
        for drink in NIGHT_DRINKS:
            if frozenset(drink["ingredients"]) == ingredients_set:
                return {"name": drink["name"], "price": drink["base_price"]}
    
    return None

def update_rank(user: UserData) -> str:
    unique_count = len(user.unique_drinks)
    rank = "Новичок"
    for threshold, rank_name in sorted(RANKS.items()):
        if unique_count >= threshold:
            rank = rank_name
    return rank

def update_mood(user: UserData, delta: int):
    if user.mood_boost_remaining > 0:
        delta += 2
        user.mood_boost_remaining -= 1
    current_idx = MOOD_LEVELS.index(user.mood_level)
    new_idx = max(0, min(len(MOOD_LEVELS) - 1, current_idx + delta))
    user.mood_level = MOOD_LEVELS[new_idx]

def get_auth_user(authorization: str = Header(...)) -> UserData:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Unauthorized")
    token = authorization.replace("Bearer ", "")
    for user in users_db.values():
        if user.token == token:
            return user
    raise HTTPException(status_code=401, detail="Unauthorized")


@app.post("/register")
async def register():
    user_id = f"BAR-{str(uuid.uuid4().int)[:8]}"
    token = uuid.uuid4().hex
    users_db[user_id] = UserData(id=user_id, token=token)
    return {"status": "ok", "id": user_id, "token": token}

@app.post("/reset")
async def reset(user: UserData = Depends(get_auth_user)):
    user.balance = 100
    user.mood_level = "normal"
    user.orders = []
    user.drinks_ordered = []
    user.unique_drinks = set()
    user.used_promocodes = set()
    user.free_drink_available = False
    user.night_unlocked = False
    user.mood_boost_remaining = 0
    return {"status": "ok"}

@app.get("/menu")
async def get_menu(user: UserData = Depends(get_auth_user), x_time: Optional[str] = Header(None)):
    return {
        "status": "ok", 
        "drinks": get_menu_by_time(x_time, user), 
        "balance": user.balance, 
        "mood_level": user.mood_level
    }

@app.post("/order")
async def order(request: OrderRequest, user: UserData = Depends(get_auth_user), x_time: Optional[str] = Header(None)):
    drink = get_drink_by_name(request.name, x_time, user)
    if not drink:
        return {"status": "error", "error": "unknown_drink", "balance": user.balance, "mood_level": user.mood_level}
    
    price = 0 if user.free_drink_available else drink["price"]
    if user.free_drink_available:
        user.free_drink_available = False
    
    if user.balance < price:
        update_mood(user, -1)
        return {"status": "error", "error": "insufficient_funds", "price": drink["price"], "balance": user.balance, "mood_level": user.mood_level}
    
    user.balance -= price
    is_unique = request.name not in user.unique_drinks
    user.unique_drinks.add(request.name)
    user.drinks_ordered.append(request.name)
    user.orders.append({"drink": request.name, "price": drink["price"] if price > 0 else 0, "method": "order"})
    update_mood(user, 1 if is_unique else -1)
    
    return {"status": "ok", "drink": request.name, "price": price, "balance": user.balance, "mood_level": user.mood_level}

@app.post("/mix")
async def mix(request: MixRequest, user: UserData = Depends(get_auth_user), x_time: Optional[str] = Header(None)):
    for ing in request.ingredients:
        if ing not in INGREDIENTS:
            return {"status": "error", "error": "unknown_ingredient", "balance": user.balance, "mood_level": user.mood_level}
    
    recipe = get_recipe_match(request.ingredients, x_time)
    
    if not recipe:
        return {"status": "error", "error": "unknown_recipe", "balance": user.balance, "mood_level": user.mood_level}
    
    if user.balance < recipe["price"]:
        update_mood(user, -1)
        return {"status": "error", "error": "insufficient_funds", "price": recipe["price"], "balance": user.balance, "mood_level": user.mood_level}
    
    user.balance -= recipe["price"]
    is_unique = recipe["name"] not in user.unique_drinks
    user.unique_drinks.add(recipe["name"])
    user.drinks_ordered.append(recipe["name"])
    user.orders.append({"drink": recipe["name"], "price": recipe["price"], "method": "mix"})
    update_mood(user, 1 if is_unique else -1)
    
    return {"status": "ok", "drink": recipe["name"], "price": recipe["price"], "balance": user.balance, "mood_level": user.mood_level}

@app.get("/balance")
async def get_balance(user: UserData = Depends(get_auth_user)):
    return {"status": "ok", "balance": user.balance, "mood_level": user.mood_level}

@app.post("/tip")
async def tip(request: TipRequest, user: UserData = Depends(get_auth_user)):
    if request.amount <= 0:
        return {"status": "error", "error": "invalid_amount", "balance": user.balance, "mood_level": user.mood_level}
    if user.balance < request.amount:
        return {"status": "error", "error": "insufficient_funds", "balance": user.balance, "mood_level": user.mood_level}
    
    user.balance -= request.amount
    if request.amount >= 10:
        update_mood(user, 2)
    elif request.amount >= 5:
        update_mood(user, 1)
    
    return {"status": "ok", "tip": request.amount, "balance": user.balance, "mood_level": user.mood_level}

@app.get("/history")
async def get_history(user: UserData = Depends(get_auth_user)):
    return {"status": "ok", "orders": user.orders, "balance": user.balance, "mood_level": user.mood_level}

@app.get("/profile")
async def get_profile(user: UserData = Depends(get_auth_user)):
    return {
        "status": "ok",
        "id": user.id,
        "rank": update_rank(user),
        "total_orders": len(user.drinks_ordered),
        "unique_drinks": len(user.unique_drinks),
        "favorite_drink": max(set(user.drinks_ordered), key=user.drinks_ordered.count) if user.drinks_ordered else None,
        "bar_closed": False
    }


@app.get("/secret")
async def secret_endpoint(user: UserData = Depends(get_auth_user)):
    """Открывается после 5 уникальных напитков"""
    if len(user.unique_drinks) >= 5:
        return {
            "status": "ok", 
            "secret": "ABSINTHE_IS_THE_KEY", 
            "message": "Ты нашёл путь к истине! Абсент открывает секреты..."
        }
    return JSONResponse(
        status_code=429, 
        content={"status": "error", "error": "too_many_requests", "required": 5, "current": len(user.unique_drinks)}
    )

@app.get("/party")
async def party_endpoint(user: UserData = Depends(get_auth_user)):
    """Пасхалка - вечеринка (требует хорошего настроения)"""
    if user.mood_level in ["ecstatic", "happy"]:
        return {"status": "ok", "message": "🎉 БАР УСТРОИЛ ВЕЧЕРИНКУ! 🎉", "mood_level": user.mood_level}
    return {"status": "error", "error": "not_in_mood", "required_mood": "happy or ecstatic", "current_mood": user.mood_level}

@app.get("/happy_hour")
async def happy_hour(user: UserData = Depends(get_auth_user), x_time: Optional[str] = Header(None)):
    """Счастливый час - скидки ночью"""
    period = get_time_period(x_time)
    if period == "night":
        return {"status": "ok", "discount": 50, "message": "🌙 Ночные скидки 50%! 🌙"}
    return {"status": "ok", "discount": 0, "message": "Счастливый час только ночью (23:00 - 05:59)"}


@app.post("/promo")
async def activate_promo(request: PromoRequest, user: UserData = Depends(get_auth_user)):
    global promo_enabled
    if not promo_enabled:
        raise HTTPException(status_code=404, detail={"status": "error", "error": "not_found"})
    
    code = request.code.upper()
    if code not in PROMOCODES:
        return {"status": "error", "error": "invalid_code", "balance": user.balance, "mood_level": user.mood_level}
    
    if code in user.used_promocodes:
        return {"status": "error", "error": "already_used", "balance": user.balance, "mood_level": user.mood_level}
    
    promo = PROMOCODES[code]
    
    if promo["effect"] == "balance":
        user.balance += promo["reward"]
    elif promo["effect"] == "free_drink":
        user.free_drink_available = True
    elif promo["effect"] == "mood_boost":
        user.mood_boost_remaining = promo["max_uses"]
        update_mood(user, 2)
    elif promo["effect"] == "unlock_night":
        user.night_unlocked = True
    elif promo["effect"] == "legend_rank":
        while len(user.unique_drinks) < 20:
            user.unique_drinks.add(f"LEGEND_{len(user.unique_drinks)}")
    
    user.used_promocodes.add(code)
    return {"status": "ok", "code": code, "balance": user.balance, "mood_level": user.mood_level}

@app.get("/promo")
async def get_active_promos(user: UserData = Depends(get_auth_user)):
    global promo_enabled
    if not promo_enabled:
        raise HTTPException(status_code=404, detail={"status": "error", "error": "not_found"})
    
    active = []
    for code, promo in PROMOCODES.items():
        if code not in user.used_promocodes:
            active.append({"code": code, "remaining": promo["max_uses"]})
    
    return {"status": "ok", "active": active, "balance": user.balance, "mood_level": user.mood_level}


@app.post("/admin/promo")
async def admin_promo(request: AdminPromoRequest):
    global promo_enabled
    if request.key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Forbidden")
    promo_enabled = request.enabled
    return {"status": "ok", "promo_enabled": promo_enabled}

@app.get("/admin/promo")
async def get_admin_promo_status():
    return {"promo_enabled": promo_enabled}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
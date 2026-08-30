import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.database import SessionLocal, engine, Base
from backend.models import User, AgentState, FoodOffer
from backend.auth import get_password_hash

def reset_and_seed():
    print("Resetting database...")
    # Drop all tables and recreate them to ensure a clean slate
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        print("Creating master admin account...")
        admin_user = User(
            username="admin",
            hashed_password=get_password_hash("admin123"),
            role="admin",
            name="System Administrator",
            trust_score=1.0
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        
        agent_admin = AgentState(user_id=admin_user.id)
        db.add(agent_admin)
        
        print("Creating Restaurant accounts...")
        rest1 = User(
            username="spice_garden",
            hashed_password=get_password_hash("rest123"),
            role="restaurant",
            name="Spice Garden Restaurant",
            latitude=28.6139,
            longitude=77.2090
        )
        rest2 = User(
            username="urban_bistro",
            hashed_password=get_password_hash("rest123"),
            role="restaurant",
            name="Urban Bistro",
            latitude=28.6250,
            longitude=77.2150
        )
        db.add_all([rest1, rest2])
        db.commit()
        db.refresh(rest1)
        db.refresh(rest2)

        db.add_all([
            AgentState(user_id=rest1.id),
            AgentState(user_id=rest2.id)
        ])

        print("Creating NGO / Institution accounts...")
        ngo1 = User(
            username="hope_foundation",
            hashed_password=get_password_hash("ngo123"),
            role="ngo",
            name="Hope Food Foundation",
            latitude=28.6200,
            longitude=77.2100,
            trust_score=0.9
        )
        ngo2 = User(
            username="care_and_share",
            hashed_password=get_password_hash("ngo123"),
            role="ngo",
            name="Care & Share NGO",
            latitude=28.6050,
            longitude=77.1950,
            trust_score=0.85
        )
        db.add_all([ngo1, ngo2])
        db.commit()
        db.refresh(ngo1)
        db.refresh(ngo2)

        db.add_all([
            AgentState(user_id=ngo1.id, active=True, requested_food_types="all", max_distance_km=15.0),
            AgentState(user_id=ngo2.id, active=True, requested_food_types="all", max_distance_km=20.0)
        ])
        db.commit()

        print("Creating initial food offers...")
        offer1 = FoodOffer(
            restaurant_id=rest1.id,
            food_type="Rice and Meal Trays",
            quantity=50,
            expiry_hours=6,
            auto_accept=True
        )
        offer2 = FoodOffer(
            restaurant_id=rest2.id,
            food_type="Fresh Bakery Bread & Pastries",
            quantity=30,
            expiry_hours=4,
            auto_accept=False
        )
        db.add_all([offer1, offer2])
        db.commit()

        # Run orchestrator to match initial offers
        from backend.orchestrator import run_orchestrator
        run_orchestrator(db)

        print("\n==========================================")
        print("Success! Seeded Users for all 3 Roles:")
        print(" 1. ADMIN:")
        print("    Username: 'admin' | Password: 'admin123'")
        print(" 2. RESTAURANT USERS:")
        print("    Username: 'spice_garden' | Password: 'rest123'")
        print("    Username: 'urban_bistro'  | Password: 'rest123'")
        print(" 3. NGO / INSTITUTION USERS:")
        print("    Username: 'hope_foundation' | Password: 'ngo123'")
        print("    Username: 'care_and_share'  | Password: 'ngo123'")
        print("==========================================\n")
    except Exception as e:
        print(f"Error seeding database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    reset_and_seed()

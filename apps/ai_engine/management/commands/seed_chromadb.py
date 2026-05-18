import os
from django.core.management.base import BaseCommand
from apps.ai_engine.rag_store import RAGStore

class Command(BaseCommand):
    help = 'Seeds ChromaDB with common Pakistani food prices for the AI RAG pipeline'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.WARNING('Initializing RAG Store and loading embedding model... (This may take a minute on first run)'))
        store = RAGStore()
        
        if not store.collection:
            self.stdout.write(self.style.ERROR('Failed to initialize ChromaDB collection.'))
            return

        # Dataset of 50+ common Pakistani foods and approximate prices
        base_foods = [
            {"id": "food_1", "name": "Chicken Breast (Boneless)", "price_info": "1200 PKR per kg"},
            {"id": "food_2", "name": "Chicken (With Bone)", "price_info": "800 PKR per kg"},
            {"id": "food_3", "name": "Beef (Boti)", "price_info": "1100 PKR per kg"},
            {"id": "food_4", "name": "Beef Keema (Minced)", "price_info": "1200 PKR per kg"},
            {"id": "food_5", "name": "Mutton", "price_info": "2200 PKR per kg"},
            {"id": "food_6", "name": "Eggs (Farm)", "price_info": "350 PKR per dozen (approx 30 PKR per egg)"},
            {"id": "food_7", "name": "Milk (Loose/Fresh)", "price_info": "220 PKR per liter"},
            {"id": "food_8", "name": "Milk (Tetra Pack)", "price_info": "300 PKR per liter"},
            {"id": "food_9", "name": "Yogurt (Dahi)", "price_info": "200 PKR per kg"},
            {"id": "food_10", "name": "Paneer (Cottage Cheese)", "price_info": "1500 PKR per kg"},
            {"id": "food_11", "name": "White Rice (Basmati)", "price_info": "350 PKR per kg"},
            {"id": "food_12", "name": "Brown Rice", "price_info": "450 PKR per kg"},
            {"id": "food_13", "name": "Whole Wheat Flour (Atta)", "price_info": "150 PKR per kg (approx 20 PKR per roti)"},
            {"id": "food_14", "name": "Oats (Rolled)", "price_info": "600 PKR per kg"},
            {"id": "food_15", "name": "White Bread", "price_info": "120 PKR per large loaf"},
            {"id": "food_16", "name": "Bran Bread / Brown Bread", "price_info": "150 PKR per loaf"},
            {"id": "food_17", "name": "Potatoes", "price_info": "100 PKR per kg"},
            {"id": "food_18", "name": "Sweet Potatoes", "price_info": "150 PKR per kg"},
            {"id": "food_19", "name": "Onions", "price_info": "150 PKR per kg"},
            {"id": "food_20", "name": "Tomatoes", "price_info": "120 PKR per kg"},
            {"id": "food_21", "name": "Spinach (Palak)", "price_info": "80 PKR per bundle"},
            {"id": "food_22", "name": "Cabbage", "price_info": "100 PKR per kg"},
            {"id": "food_23", "name": "Cauliflower", "price_info": "120 PKR per kg"},
            {"id": "food_24", "name": "Carrots", "price_info": "80 PKR per kg"},
            {"id": "food_25", "name": "Cucumber", "price_info": "80 PKR per kg"},
            {"id": "food_26", "name": "Bell Peppers (Capsicum)", "price_info": "250 PKR per kg"},
            {"id": "food_27", "name": "Green Chilies", "price_info": "200 PKR per kg (approx 10 PKR for a handful)"},
            {"id": "food_28", "name": "Garlic (Lehsan)", "price_info": "600 PKR per kg"},
            {"id": "food_29", "name": "Ginger (Adrak)", "price_info": "800 PKR per kg"},
            {"id": "food_30", "name": "Lentils (Moong Daal)", "price_info": "300 PKR per kg"},
            {"id": "food_31", "name": "Lentils (Masoor Daal)", "price_info": "320 PKR per kg"},
            {"id": "food_32", "name": "Lentils (Chana Daal)", "price_info": "280 PKR per kg"},
            {"id": "food_33", "name": "Lentils (Maash Daal)", "price_info": "450 PKR per kg"},
            {"id": "food_34", "name": "Chickpeas (White Chana)", "price_info": "350 PKR per kg"},
            {"id": "food_35", "name": "Red Kidney Beans (Rajma)", "price_info": "400 PKR per kg"},
            {"id": "food_36", "name": "Bananas", "price_info": "150 PKR per dozen (approx 12 PKR per banana)"},
            {"id": "food_37", "name": "Apples", "price_info": "250 PKR per kg"},
            {"id": "food_38", "name": "Oranges (Kinnow)", "price_info": "200 PKR per dozen"},
            {"id": "food_39", "name": "Mangoes (Seasonal)", "price_info": "250 PKR per kg"},
            {"id": "food_40", "name": "Peanut Butter", "price_info": "800 PKR per 500g jar"},
            {"id": "food_41", "name": "Almonds (Badam)", "price_info": "2800 PKR per kg"},
            {"id": "food_42", "name": "Walnuts (Akhrot)", "price_info": "2500 PKR per kg"},
            {"id": "food_43", "name": "Peanuts", "price_info": "800 PKR per kg"},
            {"id": "food_44", "name": "Cooking Oil (Vegetable/Canola)", "price_info": "550 PKR per liter"},
            {"id": "food_45", "name": "Olive Oil (Extra Virgin)", "price_info": "2500 PKR per liter"},
            {"id": "food_46", "name": "Desi Ghee", "price_info": "2200 PKR per kg"},
            {"id": "food_47", "name": "Butter", "price_info": "300 PKR per 200g"},
            {"id": "food_48", "name": "Fish (Rohu)", "price_info": "600 PKR per kg"},
            {"id": "food_49", "name": "Fish (Surmai/Kingfish)", "price_info": "1800 PKR per kg"},
            {"id": "food_50", "name": "Sugar", "price_info": "150 PKR per kg"},
            {"id": "food_51", "name": "Salt", "price_info": "50 PKR per kg"},
            {"id": "food_52", "name": "Black Pepper", "price_info": "1500 PKR per kg"},
            {"id": "food_53", "name": "Tandoori Naan", "price_info": "30 PKR per piece"},
            {"id": "food_54", "name": "Khamiri Roti", "price_info": "25 PKR per piece"},
            {"id": "food_55", "name": "Whole Wheat Roti (Chakki)", "price_info": "20 PKR per piece"},
            {"id": "food_56", "name": "Greek Yogurt (Imported/Premium)", "price_info": "1500 PKR per 500g"},
            {"id": "food_57", "name": "Whey Protein (Standard Import)", "price_info": "15000 PKR per 2kg jar (approx 250 PKR per scoop)"},
            {"id": "food_58", "name": "Creatine Monohydrate", "price_info": "5000 PKR per 300g"},
            {"id": "food_59", "name": "Green Tea (Loose)", "price_info": "400 PKR per 250g pack"},
            {"id": "food_60", "name": "Coffee (Instant)", "price_info": "1200 PKR per 100g jar"},
            {"id": "food_61", "name": "Dates (Khajoor)", "price_info": "800 PKR per kg"},
            {"id": "food_62", "name": "Guava (Amrood)", "price_info": "150 PKR per kg"},
            {"id": "food_63", "name": "Papaya", "price_info": "200 PKR per kg"},
            {"id": "food_64", "name": "Pomegranate (Anar)", "price_info": "400 PKR per kg"},
            {"id": "food_65", "name": "Soya Chunks", "price_info": "600 PKR per kg"},
            {"id": "food_66", "name": "Cinnamon (Darchini)", "price_info": "200 PKR per 100g"},
            {"id": "food_67", "name": "Turmeric (Haldi)", "price_info": "150 PKR per 100g"},
            {"id": "food_68", "name": "Honey (Pure)", "price_info": "1500 PKR per kg"},
            {"id": "food_69", "name": "Quinoa", "price_info": "1800 PKR per kg"},
            {"id": "food_70", "name": "Chia Seeds", "price_info": "2000 PKR per kg"},
            {"id": "food_71", "name": "Flax Seeds (Alsi)", "price_info": "600 PKR per kg"},
            {"id": "food_72", "name": "Lemon", "price_info": "300 PKR per kg"},
        ]

        self.stdout.write(f"Inserting {len(base_foods)} food items into ChromaDB...")
        store.add_foods(base_foods)
        self.stdout.write(self.style.SUCCESS(f'Successfully populated ChromaDB with {len(base_foods)} items!'))

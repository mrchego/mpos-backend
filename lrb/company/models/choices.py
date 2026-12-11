from django.db import models


class BusinessCategory(models.TextChoices):
    """What kind of business a company runs. Stored as the first value, shown as the label."""

    FOOD_BEVERAGE_HOSPITALITY = "FOOD_BEVERAGE_HOSPITALITY", "Food, Beverage & Hospitality"
    GENERAL_RETAIL = "GENERAL_RETAIL", "General Retail"
    MINI_MART = "MINI_MART", "Mini Mart"
    ELECTRONIC_SHOP = "ELECTRONIC_SHOP", "Electronic Shop"
    GENERAL_WHOLESALE = "GENERAL_WHOLESALE", "General Wholesale"
    WINES_AND_SPIRITS = "WINES_AND_SPIRITS", "Wines & Spirits"
    FASHION_BOUTIQUE = "FASHION_BOUTIQUE", "Fashion Boutique"
    BEAUTY_SALON_BARBER = "BEAUTY_SALON_BARBER", "Beauty Salon & Barber Shop"
    BEAUTY_SHOP = "BEAUTY_SHOP", "Beauty Shop"
    GYM_SERVICE_PROVIDERS = "GYM_SERVICE_PROVIDERS", "Gym & Service Providers"
    FURNITURE_HARDWARE = "FURNITURE_HARDWARE", "Furniture & Hardware"
    CHEMIST_DISPENSARY = "CHEMIST_DISPENSARY", "Chemist & Dispensary"
    CARWASH = "CARWASH", "Carwash"
    SERVICE_PROFESSIONAL = "SERVICE_PROFESSIONAL", "Service Professional"
    OTHERS = "OTHERS", "Others"

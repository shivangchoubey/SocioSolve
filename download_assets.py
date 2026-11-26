import os
import urllib.request
import urllib.error
from PIL import Image

IMAGES = [
    # Hero
    ("static/images/hero/hero-main.jpg", "https://images.unsplash.com/photo-1595278069441-2cf29f8005a4?auto=format&fit=crop&w=1920&q=85"),
    ("static/images/hero/hero-secondary.jpg", "https://images.unsplash.com/photo-1589923188900-85dae523342b?auto=format&fit=crop&w=1200&q=85"),

    # Purpose / Impact
    ("static/images/impact/purpose-field.jpg", "https://images.unsplash.com/photo-1577962917302-cd874c4e31d2?auto=format&fit=crop&w=1200&q=85"),
    ("static/images/impact/community-voice.jpg", "https://images.unsplash.com/photo-1531206715517-5c0ba140b2b8?auto=format&fit=crop&w=1200&q=85"),

    # Challenges
    ("static/images/challenges/agriculture/irrigation-monitoring.jpg", "https://images.unsplash.com/photo-1625246333195-78d9c38ad449?auto=format&fit=crop&w=1000&q=85"),
    ("static/images/challenges/healthcare/rural-clinic.jpg", "https://images.unsplash.com/photo-1584515979956-d9f6e5d09982?auto=format&fit=crop&w=1000&q=85"),
    ("static/images/challenges/education/village-school.jpg", "https://images.unsplash.com/photo-1509062522246-3755977927d7?auto=format&fit=crop&w=1000&q=85"),
    ("static/images/challenges/environment/reforestation.jpg", "https://images.unsplash.com/photo-1542601906990-b4d3fb778b09?auto=format&fit=crop&w=1000&q=85"),
    ("static/images/challenges/water/rainwater-harvesting.jpg", "https://images.unsplash.com/photo-1534447677768-be436bb09401?auto=format&fit=crop&w=1000&q=85"),
    ("static/images/challenges/waste-management/plastic-recycling.jpg", "https://images.unsplash.com/photo-1532996122724-e3c354a0b15b?auto=format&fit=crop&w=1000&q=85"),
    ("static/images/challenges/rural-development/solar-lighting.jpg", "https://images.unsplash.com/photo-1509391365360-2e959784a276?auto=format&fit=crop&w=1000&q=85"),
    ("static/images/challenges/energy/biogas-clean-energy.jpg", "https://images.unsplash.com/photo-1497435334941-8c899ee9e8e9?auto=format&fit=crop&w=1000&q=85"),

    # Stakeholders & Collaboration
    ("static/images/universities/research-lab.jpg", "https://images.unsplash.com/photo-1581093458791-9f3c3900df4b?auto=format&fit=crop&w=1200&q=85"),
    ("static/images/partnerships/industry-workshop.jpg", "https://images.unsplash.com/photo-1517245386807-bb43f82c33c4?auto=format&fit=crop&w=1200&q=85"),
    ("static/images/partnerships/industry-collab.jpg", "https://images.unsplash.com/photo-1522071820081-009f0129c71c?auto=format&fit=crop&w=1200&q=85"),
    ("static/images/universities/campus-1.jpg", "https://images.unsplash.com/photo-1562774053-701939374585?auto=format&fit=crop&w=1000&q=85"),
    ("static/images/universities/campus-2.jpg", "https://images.unsplash.com/photo-1523240795612-9a054b0db644?auto=format&fit=crop&w=1000&q=85"),

    # Featured Solutions / Projects
    ("static/images/projects/project-irrigation.jpg", "https://images.unsplash.com/photo-1592982537447-7440770cbfc9?auto=format&fit=crop&w=1200&q=85"),
    ("static/images/projects/project-telemedicine.jpg", "https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=1200&q=85"),
    ("static/images/projects/project-plastic.jpg", "https://images.unsplash.com/photo-1605600659908-0ef719419d41?auto=format&fit=crop&w=1200&q=85"),
]

def download_images():
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    for dest_path, url in IMAGES:
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        if os.path.exists(dest_path) and os.path.getsize(dest_path) > 10000:
            print(f"Already exists: {dest_path} ({os.path.getsize(dest_path)} bytes)")
            continue
        try:
            print(f"Downloading: {dest_path}...")
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = resp.read()
                with open(dest_path, 'wb') as f:
                    f.write(data)
            # Verify image with PIL
            with Image.open(dest_path) as img:
                img.verify()
            print(f"Saved & verified: {dest_path} ({len(data)} bytes)")
        except Exception as e:
            print(f"Error downloading {dest_path}: {e}")

if __name__ == '__main__':
    download_images()

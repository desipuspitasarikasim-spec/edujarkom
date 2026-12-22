
import pandas as pd
from sklearn.tree import DecisionTreeClassifier
import joblib

# Dataset simulasi untuk prototipe EduJarkom
data = {
    "nilai_kuis": list(range(0, 101, 5)),
    "jawaban_benar": [round(n / 20) for n in range(0, 101, 5)],
}

def tentukan_kemampuan(nilai):
    if nilai < 60:
        return "Rendah"
    elif nilai < 80:
        return "Sedang"
    return "Tinggi"

data["kemampuan"] = [
    tentukan_kemampuan(nilai)
    for nilai in data["nilai_kuis"]
]

df = pd.DataFrame(data)

X = df[["nilai_kuis", "jawaban_benar"]]
y = df["kemampuan"]

model = DecisionTreeClassifier(random_state=42)
model.fit(X, y)

joblib.dump(model, "model_edujarkom.pkl")

print("Model AI EduJarkom berhasil diperbarui!")
print("Rendah: 0-59")
print("Sedang: 60-79")
print("Tinggi: 80-100")

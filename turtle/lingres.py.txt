# Lineare Regression mit ungenauen (realistischen) Daten
# Körpergröße -> Schuhgröße

def main():
    try:
        from sklearn.linear_model import LinearRegression
        import matplotlib.pyplot as plt
    except Exception as e:
        print("❌ Benötigte Pakete fehlen (sklearn oder matplotlib).")
        print("Fehler:", e)
        return

    # -------------------------
    # 1) Trainingsdaten (ungenau!)
    # -------------------------
    # Körpergröße (cm)
    X = [
        [150], [155], [160], [165],
        [170], [175], [180], [185], [190]
    ]

    # Schuhgröße (EU) – bewusst nicht perfekt passend
    y = [
        35.5, 37.0, 38.5, 39.0,
        41.0, 40.5, 42.5, 43.0, 44.5
    ]

    # -------------------------
    # 2) Modell lernen
    # -------------------------
    model = LinearRegression()
    model.fit(X, y)

    print("✅ Modell gelernt (mit ungenauen Daten)")

    # -------------------------
    # 3) Vorhersage-Gerade
    # -------------------------
    X_lin = [[x] for x in range(145, 196)]
    y_lin = model.predict(X_lin)

    # -------------------------
    # 4) Grafik
    # -------------------------
    plt.figure()

    # Messpunkte
    plt.scatter(
        [x[0] for x in X],
        y,
        label="Messwerte (ungenau)"
    )

    # Regressionsgerade
    plt.plot(
        [x[0] for x in X_lin],
        y_lin,
        label="Regressionsgerade"
    )

    plt.xlabel("Körpergröße (cm)")
    plt.ylabel("Schuhgröße (EU)")
    plt.title("Körpergröße und Schuhgröße – realistische Daten")
    plt.legend()
    plt.grid(True)

    plt.show()

    # -------------------------
    # 5) Formel
    # -------------------------
    a = model.coef_[0]
    b = model.intercept_

    print(f"\nGelernte Formel:")
    print(f"  Schuhgröße ≈ {a:.2f} · Körpergröße + {b:.2f}")

if __name__ == "__main__":
    main()
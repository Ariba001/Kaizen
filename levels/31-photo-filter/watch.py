import numpy as np
photo = np.array([[200, 0, 0, 0], [200, 0, 0, 0], [200, 0, 0, 0], [200, 200, 200, 0]])
negative = 255 - photo
mirror = photo[:, ::-1]
bright = np.clip(photo + 80, 0, 255)
rng = np.random.default_rng(7)
noise = rng.integers(0, 50, size=photo.shape)
noisy = photo + noise
clean = np.where(noisy > 125, 200, 0)
print((clean == photo).all())

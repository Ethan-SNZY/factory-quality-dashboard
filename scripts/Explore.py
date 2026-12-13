import pandas as pd

x = pd.read_csv("data/secom.data", sep=r"\s+", header=None)
y = pd.read_csv("data/secom_labels.data", sep=r"\s+", header=None, names =["label", "timestamp"])

'''print(x.shape, y.shape)
print(y.head())
print(y['label'].value_counts())
print((x.isnull().mean() > 0.5).sum())
'''
y["timestamp"] = pd.to_datetime(y["timestamp"], dayfirst=True)
print(y["timestamp"].min(), y["timestamp"].max())

y["fail"] = (y["label"] == 1).astype(int)
weekly = y.groupby(y["timestamp"].dt.to_period("W"))["fail"].agg(["count", "sum", "mean"])
print(weekly.head(10))

print(y.head(5))
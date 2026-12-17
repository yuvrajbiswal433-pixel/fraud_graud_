import pandas as pd
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.preprocessing import StandardScaler
from sklearn.preprocessing import OneHotEncoder

class NumericImputer(BaseEstimator, TransformerMixin):
    def __init__(self, columns=None):
        default_columns = ['C13', 'V290', 'C8', 'card5', 'V280', 'V18', 'V22', 'D15', 'V306', 'V94', 'V87', 'V315', 'addr1', 'V285', 'V126', 'V296', 'C12', 'V53', 'V314', 'C7', 'V288', 'V95', 'V289', 'V62', 'V133', 'V101', 'V92', 'V295', 'V34', 'V281', 'V98', 'V310', 'V123', 'C9', 'V312', 'V75', 'C14', 'V103', 'V318', 'V97', 'V102', 'C11', 'V61', 'V20', 'V96', 'C4', 'V33', 'C2', 'V70', 'C1', 'V293', 'V135', 'V287', 'V32', 'V124', 'V127', 'V134', 'card2', 'card3', 'C5', 'V279', 'V291', 'V299', 'V292', 'V294', 'C10', 'V91', 'V308', 'V317', 'C6', 'V17', 'V84', 'V132', 'V54', 'V90', 'V99', 'V298', 'V282', 'V100', 'V12', 'V30', 'V283', 'D1']
        
        self.columns = columns if columns is not None else default_columns

    def fit(self, X, y=None):
        self.fitted_columns_ = [c for c in self.columns if c in X.columns]
        self.medians_ = X[self.fitted_columns_].median()
        return self

    def transform(self, X):
        X = X.copy()
        cols = [c for c in getattr(self, "fitted_columns_", self.columns) if c in X.columns]
        if cols:
            X[cols] = X[cols].fillna(self.medians_[cols])
        return X

class CategoricalImputer(BaseEstimator, TransformerMixin):
    def __init__(self):
        self.columns = [
            'P_emaildomain',
            'card4',
            'card6'
        ]
    def fit(self, X, y=None):
        self.most_frequent_ = {}
        for col in self.columns:
            self.most_frequent_[col] = X[col].mode()[0]
        return self
    def transform(self, X):
        X = X.copy()
        for col in self.columns:
            X[col] = X[col].fillna(self.most_frequent_[col])
        return X

class TopCategoryTransformer(BaseEstimator, TransformerMixin):
    def __init__(self, columns=None, n_top=10):
        self.columns = columns
        self.n_top = n_top

    def fit(self, X, y=None):
        cols = self.columns if self.columns is not None else X.select_dtypes(include=["object", "string"]).columns.tolist()
        self.top_categories_ = {}
        for col in cols:
            self.top_categories_[col] = (
                X[col]
                .value_counts(dropna=True)
                .head(self.n_top)
                .index
                .tolist()
            )
        return self

    def transform(self, X):
        X = X.copy()
        for col, top_vals in self.top_categories_.items():
            if col in X.columns:
                X[col] = X[col].where(X[col].isin(top_vals), "Other")
        return X

class NumericNormalizer(BaseEstimator, TransformerMixin):
    def __init__(self, columns=None):
        self.columns = columns

    def fit(self, X, y=None):
        self.cols_ = X.select_dtypes(include="number").columns.tolist()
        self.scaler_ = StandardScaler()
        self.scaler_.fit(X[self.cols_])
        return self

    def transform(self, X):
        X = X.copy()
        X[self.cols_] = self.scaler_.transform(X[self.cols_])
        return X

class CategoricalEncoder(BaseEstimator, TransformerMixin):
    def __init__(self):
        self.columns = ['ProductCD', 'card4', 'card6', 'P_emaildomain']
    def fit(self, X, y=None):
        self.encoder_ = OneHotEncoder(
            handle_unknown='ignore',
            sparse_output=False
        )
        self.encoder_.fit(X[self.columns])
        return self
    def transform(self, X):
        X = X.copy()
        encoded = self.encoder_.transform(X[self.columns])
        encoded_cols = self.encoder_.get_feature_names_out(self.columns)
        encoded_df = pd.DataFrame(
            encoded,
            columns=encoded_cols,
            index=X.index
        )
        X = X.drop(columns=self.columns)
        X = pd.concat([X, encoded_df], axis=1)
        return X
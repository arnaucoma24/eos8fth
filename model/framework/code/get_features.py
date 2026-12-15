import numpy as np
import pandas as pd
from rdkit import Chem
import pandas as pd
import pickle
import os
from config import fpFunc_dict
from sklearn.impute import SimpleImputer

#paths
model_path = os.path.dirname(os.path.abspath(__file__))

class FeaturesGeneration:
    def __init__(self):
        self.fingerprints = []
    def get_fingerprints(self, df, model, fp_name, split, numpy_folder):

        smiles_list = df['SMILES_stand'].to_list()

        # Rows whose features cannot be computed are left out of the matrix and
        # reported, so that their predictions stay empty instead of being made
        # from features imputed from the rest of the batch.
        failed = []
        for i, smi in enumerate(smiles_list):
            try:
                m = Chem.MolFromSmiles(smi)
                can_smi = Chem.MolToSmiles(m, True)
                fp = fpFunc_dict[fp_name](m)
                bit_array = np.asarray(fp)
                self.fingerprints.append(bit_array)
            except Exception:
                failed.append(i)

        if not self.fingerprints:
            return None, failed

        if fp_name == 'rdkDes':
            X = np.array(self.fingerprints)
            ndf = pd.DataFrame.from_records(X)
            ndf.isnull().sum().sum()
            r, _ = np.where(df.isna())
            ndf.isnull().sum().sum()

            for col in ndf.columns:
                ndf[col].fillna(ndf[col].mean(), inplace=True)
            ndf.isnull().sum().sum()
            X = ndf.iloc[:,0:].values
            fp_array = ( np.asarray((X), dtype=object) )
            X = X.astype(np.float32)
            X = np.nan_to_num(X)
            scalers_dir = os.path.join(model_path,"..","..", "checkpoints/scalers/")
            pickle_filename = '{}-rdkDes_scaler.pkl'.format(model)
            pickle_path = os.path.join(scalers_dir, pickle_filename)
            rdkDes_scaler = pickle.load(open(pickle_path, 'rb'))
            X = rdkDes_scaler.transform(X)

        else:
            fp_array = ( np.asarray((self.fingerprints), dtype=object) )
            X = np.vstack(fp_array).astype(np.float32)
            imp_median = SimpleImputer(missing_values=np.nan, strategy='median')
            imp_median.fit(X)  
            X = imp_median.transform(X)
        
#        Y = df['Label'].values
#        Y = Y.reshape(Y.shape[0],1)
#        Y = np.vstack(Y).astype(np.float32)
        final_array = X #np.concatenate((X, Y), axis=1)
        self.fingerprints = []
        return final_array, failed
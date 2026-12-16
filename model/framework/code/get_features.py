import numpy as np
import pandas as pd
from rdkit import Chem
import pandas as pd
import pickle
import os
from config import fpFunc_dict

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
            # RDKit cannot compute partial charges for some atoms (e.g. metals). Such
            # rows count as failed rather than being filled from the rest of the
            # batch, so that each prediction does not depend on the other inputs.
            X = np.array(self.fingerprints, dtype=np.float64)
            ok_rows = np.setdiff1d(np.arange(len(smiles_list)), failed)
            incomplete = ~np.isfinite(X).all(axis=1)
            failed = sorted(failed + ok_rows[incomplete].tolist())
            X = X[~incomplete]
            self.fingerprints = []
            if X.shape[0] == 0:
                return None, failed
            # Values beyond float32 (e.g. Ipc of large molecules) become the float32
            # maximum, as before; this does not depend on the batch.
            X = np.nan_to_num(X.astype(np.float32))
            scalers_dir = os.path.join(model_path,"..","..", "checkpoints/scalers/")
            pickle_filename = '{}-rdkDes_scaler.pkl'.format(model)
            pickle_path = os.path.join(scalers_dir, pickle_filename)
            rdkDes_scaler = pickle.load(open(pickle_path, 'rb'))
            X = rdkDes_scaler.transform(X)

        else:
            # Fingerprints are never NaN: a molecule either gives a full vector or fails.
            fp_array = ( np.asarray((self.fingerprints), dtype=object) )
            X = np.vstack(fp_array).astype(np.float32)

#        Y = df['Label'].values
#        Y = Y.reshape(Y.shape[0],1)
#        Y = np.vstack(Y).astype(np.float32)
        final_array = X #np.concatenate((X, Y), axis=1)
        self.fingerprints = []
        return final_array, failed
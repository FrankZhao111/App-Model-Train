"""Train and evaluate the Audiologist model; write only inside this folder."""

import os
for _key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ.setdefault(_key,'1')

import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import subprocess
import time

import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parent
GROUPS=[('age',['age_band_code'],1/3),('sex',['sex__male','sex__female'],1/math.sqrt(2)),
        ('bmi',['bmi_cat_code'],1/3),('smoking',['smoking__never','smoking__former','smoking__current'],1/math.sqrt(2)),
        ('hearing',['hearing_any'],1.0)]
FEATURES=[column for _,columns,_ in GROUPS for column in columns]
FACTORS=np.array([factor for _,columns,factor in GROUPS for _ in columns])


def digest(path):
    with path.open('rb') as source:return hashlib.file_digest(source,'sha256').hexdigest()


def make_scaler():
    return ColumnTransformer([(name,'passthrough',columns) for name,columns,_ in GROUPS],
                             transformer_weights={name:factor for name,_,factor in GROUPS},
                             remainder='drop',sparse_threshold=0,verbose_feature_names_out=False)


def estimator(k,seed,config):
    return KMeans(n_clusters=k,init='k-means++',n_init=config['n_init'],max_iter=config['max_iter'],
                  tol=config['tol'],algorithm='lloyd',random_state=seed)


def write_json(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def figures(metrics,profiles,raw,Xscaled,labels,model,train_idx):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
                         'axes.spines.right':False,'savefig.dpi':180,'figure.facecolor':'white'})
    result=ROOT/'results'
    k=int(model.n_clusters)
    fig,ax=plt.subplots(figsize=(8.6,4.8),constrained_layout=True)
    ax.plot(metrics['k'],metrics['train_rms_distance'],'o-',label='Training (70%)',color='#177E89')
    ax.plot(metrics['k'],metrics['test_rms_distance'],'s--',label='Holdout (30%)',color='#9A6043')
    ax.axvline(k,color='#596879',ls=':',lw=1.5,label=f'Kept k={k}')
    ax.set(title='Audiologist: elbow / spread comparison',xlabel='Number of clusters (k)',
           ylabel='RMS distance to assigned centroid\n(all 8 scaled columns)',xticks=metrics['k'])
    ax.grid(alpha=.18);ax.legend(frameon=False)
    for suffix in ['png','svg']:
        output=result/f'elbow_plot.{suffix}'
        fig.savefig(output)
        if suffix=='svg':output.write_text('\n'.join(line.rstrip() for line in output.read_text().splitlines())+'\n')
    plt.close(fig)

    values=np.column_stack([profiles['mean_age_band_code']/3,profiles['mean_bmi_cat_code']/3,
                            profiles['female_share'],profiles['never_smoker_share'],profiles['former_smoker_share'],
                            profiles['current_smoker_share'],profiles['hearing_trouble_share']])
    fig,ax=plt.subplots(figsize=(11.8,4.7),constrained_layout=True)
    fig.get_layout_engine().set(rect=(0,.11,1,.89))
    ax.imshow(values,vmin=0,vmax=1,cmap='Blues',aspect='auto')
    ax.set_xticks(range(7),['Age band\nmean code /3','BMI band\nmean code /3','Female','Never\nsmoker','Former\nsmoker','Current\nsmoker','Hearing\ntrouble'])
    ax.set_yticks(range(k),[f'C{int(row.cluster_id)}  n={int(row.member_count):,}\n({row.member_share*100:.1f}%)' for row in profiles.itertuples()])
    for row in range(k):
        for col in range(7):
            text=(f'{profiles.iloc[row]["mean_age_band_code"]:.2f}/3' if col==0 else
                  f'{profiles.iloc[row]["mean_bmi_cat_code"]:.2f}/3' if col==1 else f'{values[row,col]*100:.1f}%')
            ax.text(col,row,text,ha='center',va='center',color='white' if values[row,col]>.6 else '#193444',fontsize=11)
    ax.tick_params(length=0);ax.set_title('Audiologist: four cluster profiles (all records assigned)',pad=16)
    fig.text(.5,.01,'Age/BMI are category-code means, not exact ages or BMI. Cluster IDs have no risk order.',ha='center',fontsize=9,color='#51616B')
    for suffix in ['png','svg']:
        output=result/f'cluster_profiles.{suffix}'
        fig.savefig(output,bbox_inches='tight')
        if suffix=='svg':output.write_text('\n'.join(line.rstrip() for line in output.read_text().splitlines())+'\n')
    plt.close(fig)

    pca=PCA(n_components=2,svd_solver='full').fit(Xscaled[train_idx])
    unique,counts=np.unique(Xscaled,axis=0,return_counts=True)
    points=pca.transform(unique);groups=model.predict(unique);centers=pca.transform(model.cluster_centers_)
    fig,ax=plt.subplots(figsize=(8.6,5.5),constrained_layout=True)
    fig.get_layout_engine().set(rect=(0,.07,1,.93))
    palette=['#177E89','#C47C35','#735B99','#3F6D93']
    for cluster in range(k):
        mask=groups==cluster
        ax.scatter(points[mask,0],points[mask,1],s=15+counts[mask]*.08,alpha=.65,
                   color=palette[cluster%len(palette)],label=f'C{cluster+1}')
        ax.scatter(*centers[cluster],s=150,marker='X',c=palette[cluster%len(palette)],edgecolors='black',linewidth=.7)
        ax.annotate(f'C{cluster+1}',centers[cluster],xytext=(7,7),textcoords='offset points')
    variance=pca.explained_variance_ratio_*100
    ax.set(title=f'Audiologist: 2D PCA view ({variance.sum():.1f}% of scaled variance)',
           xlabel=f'Principal component 1 ({variance[0]:.1f}%)',ylabel=f'Principal component 2 ({variance[1]:.1f}%)')
    ax.grid(alpha=.16);ax.legend(frameon=False)
    fig.text(.5,.005,'Each point is an observed input profile; larger markers represent more records. Membership uses all 8 columns.',ha='center',fontsize=8.5)
    fig.savefig(result/'cluster_scatter.png',bbox_inches='tight');plt.close(fig)
    return {'pca_explained_variance_ratio':pca.explained_variance_ratio_.tolist(),'unique_profiles_plotted':len(unique)}


def documentation(summary,profiles,config,source_mix):
    selected=summary['selected_k_metrics'];checks=summary['retention_checks']
    lines=['# Audiologist model - k=4','',
           'A fitted K-means model for grouping similar diabetes-care input profiles. Hearing trouble is an input; the model returns a cluster ID, not a fitted clinical-priority score.','',
           'The portable JSON includes the shared integration metadata: `specialist: HEAR` and `source_codebook_sha256`. These identify the specialist and verify its frozen input coding.','',
           f'**Kept k=4 as requested.** Training rows: {summary["training_rows"]:,}; holdout rows: {summary["test_rows"]:,}; all {summary["all_rows"]:,} source records have assignments.','',
           '## Results','',
           f'- Holdout RMS distance: **{selected["test_rms_distance"]:.4f}**; training RMS: **{selected["train_rms_distance"]:.4f}**.',
           f'- Holdout RMS reduction versus k=1: **{summary["test_rms_reduction_vs_k1"]*100:.1f}%**.',
           f'- Holdout silhouette on a fixed random sample of {config["silhouette_sample_size"]:,} rows: **{selected["test_sample_silhouette"]:.4f}**.',
           f'- Minimum adjusted Rand index across four other initialization seeds: **{summary["minimum_initialization_ari"]:.4f}** (1 means identical assignments, allowing label renaming).','',
           'The elbow does not uniquely select four clusters. Larger k values continue to reduce spread and can improve silhouette. Four is retained as a compact segmentation because the size, holdout-fit and initialization checks below pass. It is not claimed to be the metric-optimal k.','',
           '| Practical k=4 retention check | Result |','| --- | --- |']
    lines += [f'| {name} | {"Pass" if value else "Fail"} |' for name,value in checks.items()]
    lines += ['', 'These are documented project heuristics, not statistical significance tests or clinical validation thresholds. Initialization checks reuse the same training sample; they do not establish resampling or temporal stability.','',
              f'Fits use {config["n_init"]} initializations each, seed {config["random_state"]}, and tolerance {config["tol"]}. The fit settings are saved in training_config.json.','',
              '## Cluster profiles','',
              'These summaries use all records assigned by the saved training model. C1-C4 are arbitrary IDs, not a risk ranking.','',
              '| Cluster | Members | Share | Female | Never smoker | Former smoker | Current smoker | Hearing trouble |',
              '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for row in profiles.itertuples():
        lines.append(f'| C{row.cluster_id} | {row.member_count:,} | {row.member_share:.1%} | {row.female_share:.1%} | {row.never_smoker_share:.1%} | {row.former_smoker_share:.1%} | {row.current_smoker_share:.1%} | {row.hearing_trouble_share:.1%} |')
    lines += ['', '**Interpretation limit:** the four clusters coincide exactly with the four combinations of survey-recorded sex and reported hearing trouble in all observed rows. Age, BMI and smoking vary within those groups; under this weighting they do not change the existing-record assignments. This is a compact baseline profile segmentation, not four hearing-risk levels. See `results/sex_hearing_cross_table.csv`.','',
              'Age/BMI group means are reported as category codes rather than converted into invented exact ages or BMI.','',
              '## Graphics','', '![Elbow / spread comparison](results/elbow_plot.png)','',
              'The vertical line marks k=4. Both curves use RMS distance across all eight scaled columns, so training and test curves can be compared despite different row counts.','',
              '![Cluster profiles](results/cluster_profiles.png)','',
              '[Optional 2D cluster view](results/cluster_scatter.png): PCA is used only for display; clustering still uses all eight columns.','',
              '## Files','', '| Path | Contents |','| --- | --- |',
              '| `HEAR_revised_panel.csv` / `HEAR_coded_panel.csv` | Preserved original and approved coded input data. |',
              '| `SCALING.md` | Exact factors, feature weights, examples and missing-input behavior. |',
              '| `training_config.json` / `train_model.py` | Reproducible parameters and training script. |',
              '| `model/audiologist_pipeline.joblib` | Fitted scikit-learn scaling + K-means pipeline. |',
              '| `model/audiologist_model.json` | Portable centers, feature order, scaling and frozen answer mappings. |',
              '| `model/centroids_scaled.csv` / `centroids_coded.csv` | Training centroids in model space and original coded units. |',
              '| `work_data/train_scaled.csv` / `test_scaled.csv` | Actual transformed rows with record IDs; IDs are not features. |',
              '| `work_data/record_assignments.csv` | Every original row, split, assigned cluster and Euclidean distance. |',
              '| `results/k_metrics.csv` / `summary.json` | Fit comparison, decision checks, source hashes and environment. |',
              '| `results/initialization_stability.csv` | Seed checks at fixed k=4. |',
              '| `results/cluster_profiles.csv` / `cluster_category_rates.csv` | Member summaries and all category proportions. |',
              '| `results/source_split_counts.csv` | Source-year composition of the random split. |',
              '| `tests/test_model.py` | Scaling, split, mapping and export checks. |','',
              '## Reproduce','', 'From this folder, with Python 3.11+:','', '```bash',
              'python -m pip install -r requirements.txt','python train_model.py','python -m unittest discover -s tests -v','python predict.py --example','```','',
              'The split is shuffled 70/30 by source record ID, seed 2026. Models fit only the training rows. The holdout is used for diagnostics; the exported model is not refitted on the full dataset. Duplicate feature profiles may legitimately occur in both splits, so this is not a test of performance on entirely unseen profile combinations.','',
              'Each source row has equal weight. Survey sampling weights are not included in the supplied panel or used in this model; cluster shares describe these source records, not population prevalence.','',
              'All five inputs are required for prediction in this first version. Not sure remains missing and produces an explicit incomplete-input error; it is never converted to No.','',
              f'Frozen coding version: {summary["codebook_version"]}. Source commit before this training addition: `{summary["source_commit"]}`. Training and input files are local to the Audiologist folder; no other specialist model is trained.','']
    (ROOT/'README.md').write_text('\n'.join(lines))


def main():
    started=time.perf_counter()
    config=json.loads((ROOT/'training_config.json').read_text())
    book=json.loads((REPO/'master_codebook.json').read_text())
    if book['codebook_version']!=config['codebook_version']:
        raise ValueError('Training config requires its documented codebook version')
    for name in ['model','work_data','results']:(ROOT/name).mkdir(exist_ok=True)
    source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()
    raw_path,coded_path=ROOT/'HEAR_revised_panel.csv',ROOT/'HEAR_coded_panel.csv'
    source_hashes={path.name:digest(path) for path in [raw_path,coded_path]}
    raw=pd.read_csv(raw_path);coded=pd.read_csv(coded_path)
    if coded.columns.tolist()!=['source_record_id',*FEATURES] or coded.isna().any().any():
        raise ValueError('Unexpected columns or missing values')
    if not coded['source_record_id'].is_unique or not raw['source_record_id'].equals(coded['source_record_id']):
        raise ValueError('IDs must be unique and aligned')
    X=coded[FEATURES]
    train_idx,test_idx=train_test_split(np.arange(len(X)),test_size=config['test_fraction'],random_state=config['random_state'])
    scaler=make_scaler().fit(X.iloc[train_idx])
    if scaler.get_feature_names_out().tolist()!=FEATURES:raise ValueError('Scaler changed column order')
    scaled=scaler.transform(X)
    np.testing.assert_allclose(scaled,X.to_numpy()*FACTORS,rtol=0,atol=1e-15)
    models={};metric_rows=[]
    with threadpool_limits(limits=config['thread_limit']):
        for k in config['candidate_ks']:
            fit_start=time.perf_counter();model=estimator(k,config['random_state'],config).fit(scaled[train_idx])
            train_dist=model.transform(scaled[train_idx]).min(axis=1)
            test_dist=model.transform(scaled[test_idx]).min(axis=1)
            test_labels=model.predict(scaled[test_idx])
            score=float(silhouette_score(scaled[test_idx],test_labels,sample_size=min(config['silhouette_sample_size'],len(test_idx)),random_state=config['random_state'])) if k>1 else None
            metric_rows.append({'k':k,'train_rows':len(train_idx),'test_rows':len(test_idx),
                                'train_sse':float(np.sum(train_dist**2)),'test_sse':float(np.sum(test_dist**2)),
                                'train_rms_distance':float(np.sqrt(np.mean(train_dist**2))),
                                'test_rms_distance':float(np.sqrt(np.mean(test_dist**2))),
                                'test_sample_silhouette':score,'iterations':int(model.n_iter_),
                                'fit_seconds':time.perf_counter()-fit_start})
            models[k]=model
            print(f'k={k}: test RMS={metric_rows[-1]["test_rms_distance"]:.4f}; silhouette={score}',flush=True)
        selected=models[config['preferred_k']]
        reference=selected.predict(scaled[test_idx]);stability=[]
        for seed in config['initialization_check_seeds']:
            alternative=estimator(config['preferred_k'],seed,config).fit(scaled[train_idx])
            stability.append({'seed':seed,'adjusted_rand_index':float(adjusted_rand_score(reference,alternative.predict(scaled[test_idx]))),
                              'train_inertia':float(alternative.inertia_)})
    metrics=pd.DataFrame(metric_rows);labels=selected.predict(scaled);cluster_id=labels+1
    selected_row=metric_rows[config['candidate_ks'].index(config['preferred_k'])]
    reduction=1-selected_row['test_rms_distance']/metric_rows[0]['test_rms_distance']
    train_counts=np.bincount(selected.predict(scaled[train_idx]),minlength=config['preferred_k'])
    test_counts=np.bincount(reference,minlength=config['preferred_k'])
    minimum_ari=min(row['adjusted_rand_index'] for row in stability)
    limits=config['retention_checks']
    checks={'all_four_clusters_present_in_train_and_test':bool(np.all(train_counts>0) and np.all(test_counts>0)),
            'each_training_cluster_at_least_2_percent':bool(train_counts.min()/len(train_idx)>=limits['minimum_cluster_share']),
            'holdout_rms_reduction_at_least_15_percent':bool(reduction>=limits['minimum_test_rms_reduction_vs_k1']),
            'train_test_rms_gap_within_10_percent':bool(abs(selected_row['test_rms_distance']/selected_row['train_rms_distance']-1)<=limits['maximum_absolute_relative_test_train_rms_gap']),
            'initialization_ari_at_least_0_9':bool(minimum_ari>=limits['minimum_initialization_ari']),
            'holdout_sample_silhouette_at_least_0_2':bool(selected_row['test_sample_silhouette']>=limits['minimum_test_sample_silhouette']),
            'fit_stopped_before_iteration_limit':bool(selected.n_iter_<config['max_iter'])}
    if not all(checks.values()):raise RuntimeError('Preferred k=4 needs review before export: '+json.dumps(checks))
    split=np.full(len(X),'train',dtype=object);split[test_idx]='test'
    distances=selected.transform(scaled).min(axis=1)
    assignments=pd.DataFrame({'data_row':np.arange(1,len(X)+1),'source_record_id':coded['source_record_id'],
                              'split':split,'cluster_id':cluster_id,'distance_to_centroid':distances})
    assignments.to_csv(ROOT/'work_data/record_assignments.csv',index=False)
    for name,indices in [('train',train_idx),('test',test_idx)]:
        export=pd.DataFrame(scaled[indices],columns=FEATURES)
        export.insert(0,'source_record_id',coded.iloc[indices]['source_record_id'].to_numpy())
        export.to_csv(ROOT/f'work_data/{name}_scaled.csv',index=False)
    profiles=[];category_rates=[]
    for cluster in range(config['preferred_k']):
        mask=labels==cluster;members=X.loc[mask];n=len(members)
        profiles.append({'cluster_id':cluster+1,'member_count':n,'member_share':n/len(X),
                         'train_members':int(np.sum(mask[train_idx])),'test_members':int(np.sum(mask[test_idx])),
                         'mean_age_band_code':float(members['age_band_code'].mean()),
                         'mean_bmi_cat_code':float(members['bmi_cat_code'].mean()),
                         'female_share':float(members['sex__female'].mean()),
                         'never_smoker_share':float(members['smoking__never'].mean()),
                         'former_smoker_share':float(members['smoking__former'].mean()),
                         'current_smoker_share':float(members['smoking__current'].mean()),
                         'hearing_trouble_share':float(members['hearing_any'].mean())})
        for field in book['specialists']['HEAR']['input_fields']:
            for value,count in raw.loc[mask,field].value_counts().items():
                category_rates.append({'cluster_id':cluster+1,'field':field,'category':value,'count':int(count),'share':float(count/n)})
    profiles=pd.DataFrame(profiles)
    cross_table=raw[['sex','hearing_any']].copy();cross_table['cluster_id']=cluster_id
    cross_table=cross_table.groupby(['sex','hearing_any','cluster_id']).size().reset_index(name='rows')
    cross_table.to_csv(ROOT/'results/sex_hearing_cross_table.csv',index=False)
    matches_cross_table=bool(len(cross_table)==4 and cross_table.groupby(['sex','hearing_any'])['cluster_id'].nunique().max()==1)
    profiles.to_csv(ROOT/'results/cluster_profiles.csv',index=False)
    pd.DataFrame(category_rates).to_csv(ROOT/'results/cluster_category_rates.csv',index=False)
    metrics.to_csv(ROOT/'results/k_metrics.csv',index=False)
    pd.DataFrame(stability).to_csv(ROOT/'results/initialization_stability.csv',index=False)
    source_mix=raw[['source','source_year']].copy();source_mix['split']=split
    source_mix=source_mix.groupby(['source','source_year','split']).size().reset_index(name='rows')
    source_mix.to_csv(ROOT/'results/source_split_counts.csv',index=False)
    for name,centers in [('scaled',selected.cluster_centers_),('coded',selected.cluster_centers_/FACTORS)]:
        export=pd.DataFrame(centers,columns=FEATURES);export.insert(0,'cluster_id',np.arange(1,config['preferred_k']+1))
        export.to_csv(ROOT/f'model/centroids_{name}.csv',index=False)
    pipeline=Pipeline([('scaling',scaler),('kmeans',selected)])
    joblib.dump(pipeline,ROOT/'model/audiologist_pipeline.joblib',compress=3)
    artifact={'model_type':'KMeans','specialist':'HEAR','model_version':config['model_version'],'codebook_version':book['codebook_version'],
              'k':config['preferred_k'],'cluster_id_offset':1,'feature_order':FEATURES,
              'scaling_multipliers':FACTORS.tolist(),'centroids_scaled':selected.cluster_centers_.tolist(),
              'input_fields':book['specialists']['HEAR']['input_fields'],
              'encoding_fields':{name:book['fields'][name] for name in book['specialists']['HEAR']['input_fields']},
              'missing_policy':book['missing_policy'],'binary_input_codes':book['binary_input_codes'],
              'source_commit':source_commit,'source_sha256':source_hashes,
              'source_codebook_sha256':digest(REPO/'master_codebook.json'),'training_rows':len(train_idx),
              'test_rows':len(test_idx),'random_state':config['random_state']}
    write_json(ROOT/'model/audiologist_model.json',artifact)
    plot_metadata=figures(metrics,profiles,raw,scaled,labels,selected,train_idx)
    summary={'model_version':config['model_version'],'codebook_version':book['codebook_version'],'selected_k':config['preferred_k'],
             'all_rows':len(X),'training_rows':len(train_idx),'test_rows':len(test_idx),'numeric_features':len(FEATURES),
             'unique_input_profiles':len(np.unique(scaled,axis=0)),'feature_order':FEATURES,
             'source_commit':source_commit,'source_sha256':source_hashes,
             'source_codebook_sha256':digest(REPO/'master_codebook.json'),'config':config,
             'selected_k_metrics':{key:value for key,value in selected_row.items() if key!='fit_seconds'},
             'test_rms_reduction_vs_k1':reduction,'minimum_initialization_ari':minimum_ari,
             'retention_checks':checks,'retained_k4':True,'original_files_unchanged':True,
             'partition_matches_sex_and_reported_hearing_cross_table':matches_cross_table,
             'timing_seconds':time.perf_counter()-started,
             'environment':{name:importlib.metadata.version(name) for name in ['numpy','pandas','scikit-learn','matplotlib','joblib','threadpoolctl']},
             'plot_metadata':plot_metadata}
    for path in [raw_path,coded_path]:
        if digest(path)!=source_hashes[path.name]:raise RuntimeError('Input data changed during training')
    write_json(ROOT/'results/summary.json',summary)
    documentation(summary,profiles,config,source_mix)
    print(json.dumps({'kept_k':config['preferred_k'],'checks':checks,'profiles':profiles.to_dict(orient='records'),
                      'seconds':summary['timing_seconds']},indent=2),flush=True)


if __name__=='__main__':
    main()

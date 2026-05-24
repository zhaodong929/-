| group                  | model              |     recall |       ndcg |        mrr |
|:-----------------------|:-------------------|-----------:|-----------:|-----------:|
| observed_zero_or_one   | Popularity         | 0.281233   | 0.148024   | 0.107358   |
| observed_zero_or_one   | Semantic Embedding | 0.279428   | 0.207737   | 0.185248   |
| observed_zero_or_one   | LightGCN           | 0.349112   | 0.192365   | 0.145114   |
| observed_zero_or_one   | LLM-SKGRec         | 0.296086   | 0.188753   | 0.15488    |
| cold_few               | Popularity         | 0.216266   | 0.113957   | 0.0825979  |
| cold_few               | Semantic Embedding | 0.181762   | 0.106241   | 0.0831421  |
| cold_few               | LightGCN           | 0.250154   | 0.137224   | 0.102739   |
| cold_few               | LLM-SKGRec         | 0.165126   | 0.0970973  | 0.0758448  |
| warm                   | Popularity         | 0.165388   | 0.0828676  | 0.0577883  |
| warm                   | Semantic Embedding | 0.16283    | 0.0832133  | 0.0588273  |
| warm                   | LightGCN           | 0.179881   | 0.0992497  | 0.0745595  |
| warm                   | LLM-SKGRec         | 0.0980392  | 0.0557581  | 0.0427387  |
| simulated_zero_history | Popularity         | 0.25       | 0.126938   | 0.0902698  |
| simulated_zero_history | Semantic Embedding | 0.00333333 | 0.00333333 | 0.00333333 |
| simulated_zero_history | LightGCN           | 0          | 0          | 0          |
| simulated_zero_history | LLM-SKGRec         | 0.00333333 | 0.0021031  | 0.00166667 |

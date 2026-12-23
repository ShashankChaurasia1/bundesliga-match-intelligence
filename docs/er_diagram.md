# Entity relationship diagram

```mermaid
erDiagram
    dim_league ||--o{ fact_match : contains
    dim_team ||--o{ fact_match : "home or away"
    dim_venue ||--o{ fact_match : hosts
    fact_match ||--o{ fact_goal : includes
    fact_match ||--o{ elo_rating : updates
    dim_team ||--o{ elo_rating : has
    dim_team ||--o{ table_validation : validates
    dim_league ||--o{ table_validation : validates
    dim_team ||--o{ sim_results : simulates
    dim_league ||--o{ sim_results : contains
    etl_run_log ||--o{ dq_results : records
```

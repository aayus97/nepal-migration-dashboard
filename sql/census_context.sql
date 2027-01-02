-- Keep the four source grains separate until each can yield one record per district.
create table population_2021 as
select dist as district_code, 0 as category, total as population,
       male as male_population, female as female_population
from Indv01 where prov>0 and dist>0 and gapa=0;

create table age_2021 as
select dist as district_code, agegrp as category, agegrpname as age_band,
       rowtotal as population, a_male as males, b_female as females
from Indv04 where prov>0 and dist>0 and gapa=0 and agegrp between 1 and 20;

create table literacy_2021 as
select dist as district_code, sex as category, sexname as sex_label,
       rowtotal as population_5plus, a_readwrite as literate,
       b_readonly as read_only, c_noreadwrite as cannot_read_write, d_notstd as unstated
from Indv17 where prov>0 and dist>0 and gapa=0 and agegrp=0 and sex in (0,1,2);

create table attainment_2021 as
select dist as district_code, 0 as category, rowtotal as attainment_total,
       a_earlyedu,b_primary,c_lowrsecndry,d_upprsecndry,e_slc,f_inter,
       g_graduat,h_pgraduat,i_other,j_nolevel,k_notstd
from Indv18 where prov>0 and dist>0 and gapa=0 and agegrp=0 and sex=0;

create temp view inconsistent_context as
with ages as (
    select district_code, sum(population) as n, sum(males) as m, sum(females) as f,
           sum(population) filter(where category>1) as n5
    from age_2021 group by district_code
)
select district_code from population_2021 join ages using(district_code)
join literacy_2021 l using(district_code)
where l.category=0 and (population<>n or male_population<>m or female_population<>f
    or n<>m+f or n5<>population_5plus)
union all
select district_code from literacy_2021 where population_5plus<>literate+read_only+cannot_read_write+unstated
union all
select district_code from literacy_2021 group by district_code
having sum(if(category=0,1,-1)*literate)<>0 or sum(if(category=0,1,-1)*population_5plus)<>0
union all
select district_code from attainment_2021 where attainment_total<>
    a_earlyedu+b_primary+c_lowrsecndry+d_upprsecndry+e_slc+f_inter+g_graduat+h_pgraduat+i_other+j_nolevel+k_notstd;

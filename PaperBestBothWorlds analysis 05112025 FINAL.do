import excel "G:\Meu Drive\Doutorado\Artigos Finais\Artigo Best of 2 worlds\PaperBestof2Worlds DATASET 04112025.xlsx", sheet("DATASET") firstrow clear


*ADJUSTING DATASET*

 
duplicates drop IBGE7, force


destring CareerPolParticipation2020 , replace
destring CareerPolParticipation2016 , replace
destring NEP_Golosov2016 , replace
destring NEP_Golosov2020 , replace
 


*Career Employee Political Engagement - Dummy


gen CareerPolEngagement = .

replace CareerPolEngagement = ((CareerEmployeePolPart2016 + CareerEmployeePolPart2020) / 2) / ((pop2016 + pop2020) / 2) * 1000    if !missing(CareerEmployeePolPart2016, CareerEmployeePolPart2020, pop2016, pop2020)

	
summarize CareerPolEngagement
local media_CareerPolEngagement = r(mean)

gen HighCareerPolEngagement = (CareerPolEngagement > `media_CareerPolEngagement')

*Political Competition Dummy

summarize NEP_Golosov2020
local media_nep = r(mean)

gen HighPoliticalCompetition = (NEP_Golosov2020 > `media_nep')

drop  CareerEmployeePolPart2016 OthersPolPart2016 CareerPolParticipation2016 CareerEmployeePolPart2020 OthersPolPart2020 CareerPolParticipation2020  MunTotalWorkforce2015 MunTotalWorkforce2016 MunTotalWorkforce2017 MunTotalWorkforce2018 MunTotalWorkforce2019 MunTotalWorkforce2020 MunTotalWorkforce2021 MunTotalWorkforce2022  Somadeqt_eleitor_apto2016 Somadeqt_eleitor_comp2016 Somadeqt_eleitor_abstencao201 Somadeqt_eleitor_apto2020 Somadeqt_eleitor_comp2020 Somadeqt_eleitor_abstencao202 Unnamed8 CareerPolEngagement  total_vinculos_ativos_2015 total_vinculos_ativos_2016 total_vinculos_ativos_2017 total_vinculos_ativos_2018 total_vinculos_ativos_2019 total_vinculos_ativos_2020 total_vinculos_ativos_2021  PartisanshipValue_2015 PartisanshipValue_2016 PartisanshipValue_2017 PartisanshipValue_2018 PartisanshipValue_2019 PartisanshipValue_2020 PartisanshipValue_2021 PartisanshipValue_2022 PartisanshipValue_2023 PartisanshipValue_2024 Pib2015 Pib2016 Pib2017 Pib2018 Pib2019 Pib2020 Pib2021  
 
drop if Centrolocal != 1


reshape long           PorkPaidMun_    PartisanshipValueMun_      Impostos Pibpercapita pop Cadunico MunRevenue           Estatutário EstatutárioRGPS EstatutárionaoEfetivo  MunThirdPart  MunContractHiring  MunNonProfitTransfer NEP_Golosov  Munadmpubtotal , i(IBGE7) j(Year)

 
xtset IBGE7 Year



drop if Year == 2011
drop if Year == 2012
drop if Year == 2013
drop if Year == 2022
drop if Year ==2023
drop if Year ==2024

*Missing Variables

misstable summarize 

* Treating missing variables -  Missing values in official government datasets (RAIS, Finbra, SIGA Brasil)  typically indicate the absence of execution (i.e., real zeros). Therefore, missing values for funding, workforce, and transfers  were replaced with 0, while missing values in structural variables  (e.g., total workforce, revenue, taxes) led to observation exclusion.
replace PorkPaidMun_ = 0 if missing(PorkPaidMun_)  
replace MunThirdPart = 0 if missing(MunThirdPart)
replace MunNonProfitTransfer = 0 if missing(MunNonProfitTransfer)
replace MunContractHiring = 0 if missing(MunContractHiring)
replace  Estatutário = 0 if missing(Estatutário)
replace  EstatutárioRGPS = 0 if missing(EstatutárioRGPS)
replace  EstatutárionaoEfetivo = 0 if missing(EstatutárionaoEfetivo)


*This veriables if missing it is a mistake, since there are no structural 0.
drop if missing(Munadmpubtotal, MunRevenue, Impostos)

 
**Create and rename variables**

*Dependent Variable - workfore composition

gen CareerEmployeepp = (Estatutário + EstatutárioRGPS) / (Estatutário + EstatutárioRGPS + EstatutárionaoEfetivo)
replace  CareerEmployeepp = 0 if missing(CareerEmployeepp)

gen Patronagepp = EstatutárionaoEfetivo / (Estatutário + EstatutárioRGPS + EstatutárionaoEfetivo)
replace  Patronagepp = 0 if missing(Patronagepp)

*As absolute number = pork barrel influences the total number
gen CareerEmployeeabs = Estatutário + EstatutárioRGPS
 
gen Patronageabs = EstatutárionaoEfetivo
 
*As proportion of the municipal population - per capita
gen   CareerEmployeepc  =   CareerEmployeeabs/ pop 
replace  CareerEmployeepc = 0 if missing(CareerEmployeepc)

gen   Patronagepc =   Patronageabs / pop 
replace  Patronagepc = 0 if missing(Patronagepc)

*As proportion of the total workforce 

gen   CareerEmployeetw  =   CareerEmployeeabs/ Munadmpubtotal 
replace  CareerEmployeetw = 0 if missing(CareerEmployeetw)

gen   Patronagetw =   Patronageabs / Munadmpubtotal 
replace  Patronagetw = 0 if missing(Patronagetw)
 

*Explanatory Variable - weight of porkbarrels in the municipal revenues

gen PorkBarrel = ln((PorkPaidMun_ / MunRevenue) + 1)
replace PorkBarrel = 0 if missing(PorkBarrel)
 


*Control Variables

gen TotalWorkforce = ln(Munadmpubtotal)
drop if missing(TotalWorkforce)
gen OtherWorforceNonprofit =  ln(MunNonProfitTransfer + 1)    
gen OtherWorkforceThirdPartysum =  MunThirdPart + MunContractHiring
replace OtherWorkforceThirdPartysum = 0 if missing(OtherWorkforceThirdPartysum)
gen OtherWorkforceThirdParty =  ln(OtherWorkforceThirdPartysum + 1) 
replace PartisanshipValueMun_ = 0 if missing(PartisanshipValueMun_)
gen Partisanship =  ln(PartisanshipValueMun_ + 1)   
gen    GDPpercapita = ln(Pibpercapita + 1)    
gen   Taxes = ln(Impostos + 1)  
drop if missing(Taxes)
rename  pop Populationabs
gen Population = ln(Populationabs)


gen MunicipalRevenue =  ln(MunRevenue + 1)
drop if    MunicipalRevenue < 0
 
 *correcting situations where Povertyrate >0
gen flag_cad_gt_pop = Cadunico > Populationabs if !missing( Cadunico , Populationabs )
tab Year if flag_cad_gt_pop
replace Cadunico = Populationabs if Cadunico>Populationabs & Year>=2015 & Year<=2021
gen PovertyRate = Cadunico/Populationabs if Populationabs>0
gen Poverty = ln(1 + PovertyRate)



foreach var in      Population   {
    egen z_`var' = std(`var')
}





*Period dummies


gen PreElectionYear = 1 if Year == 2015 | Year == 2019
replace PreElectionYear = 0 if missing(PreElectionYear)

gen ElectionYear = 1 if Year == 2016 | Year == 2020
replace ElectionYear = 0 if missing(ElectionYear)

gen FirstMandateYear = 1 if Year == 2017 | Year == 2021
replace FirstMandateYear = 0 if missing(FirstMandateYear)

 



*Groups of situatons


. gen Situation1 = HighPoliticalCompetition == 1 & HighCareerPolEngagement ==1

. gen Situation2 = HighPoliticalCompetition == 1 & HighCareerPolEngagement ==0

. gen Situation3 = HighPoliticalCompetition == 0 & HighCareerPolEngagement ==0

. gen Situation4 = HighPoliticalCompetition == 0 & HighCareerPolEngagement ==1


*Creating High Pork Barrel control if the result is temporal, not just concentrated in richer municipalities 
xtile quart_pork = PorkBarrel, nq(4)
gen HighPorkBarrel = (quart_pork >= 3)

*Keep only model variables**

drop  Centrolocal PorkPaidMun_ PartisanshipValueMun_ Impostos Pibpercapita Populationabs Cadunico MunRevenue Estatutário EstatutárioRGPS EstatutárionaoEfetivo MunThirdPart MunContractHiring MunNonProfitTransfer NEP_Golosov Munadmpubtotal  flag_cad_gt_pop PovertyRate Population OtherWorkforceThirdPartysum 
 
 
misstable summarize 
 
 
export excel using "G:\Meu Drive\Doutorado\Artigos Finais\Artigo Best of 2 worlds\Best of two worlds DTA final 05112025.xlsx", replace firstrow(variables)




**Descriptive analysis


tabstat CareerEmployeepp  Patronagepp   PorkBarrel TotalWorkforce Poverty GDPpercapita Taxes z_Population     Partisanship MunicipalRevenue   HighCareerPolEngagement    HighPoliticalCompetition , statistics(min median mean max sd) columns(statistics)
 


sum   CareerEmployeepp  Patronagepp   PorkBarrel TotalWorkforce Poverty GDPpercapita Taxes z_Population     Partisanship MunicipalRevenue   HighCareerPolEngagement    HighPoliticalCompetition 


   
pwcorr     CareerEmployeepp  Patronagepp   PorkBarrel TotalWorkforce Poverty GDPpercapita Taxes z_Population     Partisanship MunicipalRevenue   HighCareerPolEngagement    HighPoliticalCompetition  , star(.05)

  
**CHECKING IF PORK BARREL ASSOCIATES WITH OTHER FORMS OF HIRING - THIRD-PARTY AND NONPROFIT

xtreg OtherWorkforceThirdParty c.PorkBarrel i.Year Poverty GDPpercapita Taxes z_Population MunicipalRevenue Partisanship i.Year, fe vce(cluster IBGE7)

xtreg OtherWorforceNonprofit c.PorkBarrel i.Year Poverty GDPpercapita Taxes z_Population MunicipalRevenue Partisanship i.Year, fe vce(cluster IBGE7)



***H1A - PORKBARREL INFLUENCES WORKDFORCE PROFILE WITH TIME DEPENDENCY - ANALYSIS OF DV: CAREER EMPLOYEE - 2015 - 2021***


reg CareerEmployeepp  PorkBarrel  HighPorkBarrel  TotalWorkforce  Poverty GDPpercapita Taxes z_Population  Partisanship i.Year, robust  


. vif
 

* FE Models (2015–2021)

xtreg CareerEmployeepp  PorkBarrel  HighPorkBarrel  TotalWorkforce  Poverty GDPpercapita Taxes z_Population  Partisanship   , fe vce(cluster IBGE7)
estimates store CareerEmployeeppFE

xtreg CareerEmployeepp c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship  , fe vce(cluster IBGE7)
estimates store CareerEmployeepp


***ROBUSTNESS TEST - DISTINCT DV CAREER EMPLOYEE CALCULATION***

xtreg CareerEmployeetw c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship  , fe vce(cluster IBGE7)
estimates store CareerEmployeetw

xtreg CareerEmployeeabs c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship  , fe vce(cluster IBGE7)
estimates store CareerEmployeeabs

xtreg CareerEmployeepc c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship , fe vce(cluster IBGE7)
estimates store CareerEmployeepc

 
 ***PLACEBO TEST - H1A - PORKBARREL INFLUENCES WORKDFORCE PROFILE WITH TIME DEPENDENCY - ANALYSIS OF DV: CAREER EMPLOYEE - 2015 - 2021****

by IBGE7 (Year): gen PorkBarrel_lead1 = PorkBarrel[_n+1]


* FE Models (2015–2021)

xtreg CareerEmployeepp  PorkBarrel_lead1 c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship, fe vce(robust)
estimates store FE_CareerEmployeeppplacebo

xtreg CareerEmployeetw PorkBarrel_lead1 c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship, fe vce(robust)
estimates store FE_CareerEmployeetwplacebo

xtreg CareerEmployeeabs PorkBarrel_lead1 c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship, fe vce(robust)
estimates store FE_CareerEmployeeabsplacebo

xtreg CareerEmployeepc PorkBarrel_lead1 c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship, fe vce(robust)
estimates store FE_CareerEmployeepc
 
 

 
 
***H1B - PORKBARREL INFLUENCES WORKDFORCE PROFILE WITH TIME DEPENDENCY - ANALYSIS OF DV: PATRONAGE - 2015 - 2021***
 


 reg Patronagepp  PorkBarrel  HighPorkBarrel  TotalWorkforce  Poverty GDPpercapita Taxes z_Population  Partisanship i.Year, robust
  
. vif

 

 xtreg Patronagepp  PorkBarrel  HighPorkBarrel  TotalWorkforce  Poverty GDPpercapita Taxes z_Population  Partisanship   , fe vce(cluster IBGE7)
estimates store PatronageppFE

xtreg Patronagepp  c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship , fe  vce(cluster IBGE7  )
 
 estimates store Patronagepp

 ***ROBUSTNESS TEST - DISTINCT DV PATRONAGE CALCULATION***

 xtreg Patronagetw  c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship , fe  vce(cluster IBGE7)
 
 estimates store Patronagetw


 xtreg Patronageabs   c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship , fe  vce(cluster IBGE7)
 
 estimates store Patronageabs
 
 
 xtreg Patronagepc  c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship , fe  vce(cluster IBGE7)
 
 estimates store Patronagepc
 
 


 ***PLACEBO TEST - H1B - PORKBARREL INFLUENCES WORKDFORCE PROFILE WITH TIME DEPENDENCY - ANALYSIS OF DV: PATRONAGE - 2015 - 2021****

by IBGE7 (Year): gen PorkBarrel_lead1 = PorkBarrel[_n+1]


* FE Models (2015–2021)

xtreg Patronagepp  PorkBarrel_lead1 c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship, fe vce(robust)
estimates store FE_Patronagepplacebo

xtreg Patronagepp PorkBarrel_lead1 c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship, fe vce(robust)
estimates store FE_Patronagetwplacebo

xtreg Patronagepp PorkBarrel_lead1 c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship, fe vce(robust)
estimates store FE_Patronageabsplacebo

xtreg Patronagepp PorkBarrel_lead1 c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship, fe vce(robust)
estimates store Patronagepcplacebo



 
 
 **EXPORTING RESULTS****
 
. label variable PorkBarrel "Pork Barrel (log)"

 . label variable Poverty " Poverty (log)"
            
. label variable GDPpercapita "GDPpercapita (log)"

. label variable z_Population "Population (std)"


. label variable Partisanship "Partisanship (log)"
 
label variable Taxes "Taxes (log)"

 . label variable HighPorkBarrel "High Pork Barrel (dummy)"

*Table Results H1a and H1b 
estout  CareerEmployeeppFE CareerEmployeepp   PatronageppFE Patronagepp     ,     cells(b(star fmt(6)) se(par fmt(6)))     stats(r2 df_r bic rho)     legend label varlabels(_cons constant)     starlevels(** 0.05 *** 0.01)

*Apendix Table Results H1a and H1b - robustness test - DISTINCT DEPENDENT VARIABLES
estout   CareerEmployeetw CareerEmployeeabs CareerEmployeepc   Patronagetw Patronageabs Patronagepc   ,     cells(b(star fmt(6)) se(par fmt(6)))     stats(r2 df_r bic rho)     legend label varlabels(_cons constant)     starlevels(** 0.05 *** 0.01)

estout   CareerEmployeetw CareerEmployeeabs CareerEmployeepc   Patronagetw Patronageabs Patronagepc   ,     cells(b(star fmt(6)) se(par fmt(6)))     stats(r2 df_r bic rho)     legend label varlabels(_cons constant)     starlevels(** 0.05 *** 0.01)

 
*Apendix Table Results H1a and H1b - robustness test - REVERSE CAUSALITY

estout  FE_CareerEmployeeppplacebo  FE_CareerEmployeetwplacebo  FE_CareerEmployeeabsplacebo  FE_CareerEmployeepc   Patronageppplacebo  Patronagetwplacebo  Patronageabsplacebo  Patronagepcplacebo    ,     cells(b(star fmt(6)) se(par fmt(6)))     stats(r2 df_r bic rho)     legend label varlabels(_cons constant)     starlevels(** 0.05 *** 0.01)





***H2 - PORKBARREL INFLUENCES WORKDFORCE PROFILE WITH TIME DEPENDENCY and DEPENDENT ON POLITICAL COMPETITION AND POLITICAL PARTICIPATION OF CAREER EMPLOYEE - ANALYSIS OF DV: PATRONAGE - 2015 - 2021***
 
 
 preserve

drop if Situation1 !=1

xtreg Patronagepp  c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship,    vce(cluster IBGE7)

estimates store Patronage1 
 
restore
 
 
preserve

drop if Situation2 !=1

xtreg Patronagepp  c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship,   vce(cluster IBGE7)
 
 estimates store Patronage2
 
 
 restore
 
  preserve

drop if Situation3 !=1

xtreg Patronagepp  c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship,  vce(cluster IBGE7)

estimates store Patronage3
  
restore
 
 
 
preserve

drop if Situation4 !=1

xtreg Patronagepp  c.PorkBarrel##i.PreElection c.PorkBarrel##i.Election c.PorkBarrel##i.FirstMandate  HighPorkBarrel   TotalWorkforce    Poverty GDPpercapita Taxes z_Population     Partisanship,  vce(cluster IBGE7)

estimates store Patronage4
  
restore
 

  ***Exporting results - H2****
 
. label variable PorkBarrel "Pork Barrel (log)"

 . label variable Poverty " Poverty (log)"
            
. label variable GDPpercapita "GDPpercapita (log)"

. label variable z_Population "Population (std)"


. label variable Partisanship "Partisanship (log)"
 
label variable Taxes "Taxes (log)"

 . label variable HighPorkBarrel "High Pork Barrel (dummy)"
 
 *Table Results H2 
 
estout Patronage1 Patronage2 Patronage3 Patronage4 ,     cells(b(star fmt(6)) se(par fmt(6)))     stats(r2 df_r bic rho)     legend label varlabels(_cons constant)     starlevels(** 0.05 *** 0.01)

  


***Descriptive stats by context

table Situation1, statistic(mean Patronagepp) statistic(sd Patronagepp) statistic(count Patronagepp)

preserve
keep if Situation1 == 1
egen ibge_count = tag(IBGE7)
count if ibge_count == 1
restore

table Situation2, statistic(mean Patronagepp) statistic(sd Patronagepp) statistic(count Patronagepp)

preserve
keep if Situation2 == 1
egen ibge_count = tag(IBGE7)
count if ibge_count == 1
restore


table Situation3, statistic(mean Patronagepp) statistic(sd Patronagepp) statistic(count Patronagepp)

preserve
keep if Situation3 == 1
egen ibge_count = tag(IBGE7)
count if ibge_count == 1
restore


table Situation4, statistic(mean Patronagepp) statistic(sd Patronagepp) statistic(count Patronagepp)

preserve
keep if Situation4 == 1
egen ibge_count = tag(IBGE7)
count if ibge_count == 1
restore




 
 
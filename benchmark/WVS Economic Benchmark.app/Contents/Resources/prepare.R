# Wave 7 v6.0. Only grouped weights and counts leave R.
d = readRDS(commandArgs(TRUE)[1])
stopifnot(all(d$A_WAVE==7),all(grepl("^6-0-0", d$version)),all(d$W_WEIGHT>0))
names = attr(d$B_COUNTRY,'labels')
country = names(names)[match(as.numeric(d$B_COUNTRY),names)]
country[country=='Taiwan ROC']='Taiwan'
country[country=='Hong Kong SAR']='Hong Kong'
country[country=='Macau SAR']='Macau'
code=as.character(d$B_COUNTRY_ALPHA)
year=as.numeric(d$A_YEAR)
income=as.numeric(d$Q288)
weight=as.numeric(d$W_WEIGHT)
rows=list()
for(q in c('Q106','Q107')){
  score=as.numeric(d[[q]])
  for(group in c('national','low','high')){
    keep=score %in% 1:10
    if(group=='low') keep=keep & income %in% 1:4
    if(group=='high') keep=keep & income %in% 7:10
    z=data.frame(code,country,year,q,group,score,n=1,weight)
    rows[[paste(q,group)]]=aggregate(cbind(n,weight)~code+country+year+q+group+score,z[keep,],sum)
  }
}
out=do.call(rbind,rows)
stopifnot(length(unique(out$code))==66)
write.csv(out,'survey.csv',row.names=FALSE)
print(head(sort(tapply(out$n,paste(out$code,out$q,out$group),sum))))

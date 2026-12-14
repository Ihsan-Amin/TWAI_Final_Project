# Optional. Rebuild the anonymous frequency tables from the standard Wave 7 release.
# Run from this folder with Rscript --vanilla prepare.R /path/to/WVS.rds
args = commandArgs(trailingOnly=TRUE)
if (length(args)<1) stop("Please supply the path to the standard v6.0 RDS file")
d = readRDS(args[1])
stopifnot(all(d$A_WAVE==7), all(grepl("^6-0-0",d$version)))
countries = c(BGD="Bangladesh", BRA="Brazil", USA="United States")
keep = d$B_COUNTRY_ALPHA %in% names(countries)
d = d[keep,c("B_COUNTRY_ALPHA","A_YEAR","Q106","Q107","Q288","W_WEIGHT")]
code = as.character(d$B_COUNTRY_ALPHA)
year = as.integer(d$A_YEAR)
income = as.numeric(d$Q288)
weight = as.numeric(d$W_WEIGHT)
stopifnot(all(is.finite(weight)),all(weight>0))
band = rep("missing",length(income))
band[income %in% 1:4] = "low"
band[income %in% 5:6] = "middle"
band[income %in% 7:10] = "high"
out = list()
for (item in c("Q106","Q107")) {
  x = as.numeric(d[[item]])
  # 0 keeps item nonresponse counts for auditing. Exclude from analysis.
  x[!x %in% 1:10] = 0
  z = data.frame(country=unname(countries[code]), year=year, item=item,
                 band=band, score=x, n=1, w=weight, w2=weight^2)
  out[[item]] = aggregate(cbind(n,w,w2) ~ country+year+item+band+score, z, sum)
}
out = do.call(rbind,out)
out = out[order(out$country,out$item,out$band,out$score),]
dest = if (length(args)>1) args[2] else "survey_rebuilt.csv"
write.csv(out,dest,row.names=FALSE)
print(table(code,band))

packages <- c('getopt','future','future.apply','magrittr','TreeLS','data.table','wk','sf','terra','lidR','glue','trend','ks','nabor')
for (p in packages) {
  cat(p, '->')
  ok <- suppressWarnings(require(p, character.only=TRUE))
  cat(ifelse(ok, 'OK', 'MISSING'), '\n')
}

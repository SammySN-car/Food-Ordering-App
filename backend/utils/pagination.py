MAX_PER_PAGE=100


def page_args(args,default_per_page=20):
    """Read ?page= and ?per_page=. Returns (page, per_page, error); page is None when no page was asked for."""
    if 'page' not in args and 'per_page' not in args:
        return None,None,None
    try:
        page=int(args.get('page',1))
        per_page=int(args.get('per_page',default_per_page))
    except ValueError:
        return None,None,({'message':'page and per_page must be whole numbers'},400)
    if page<1 or not 1<=per_page<=MAX_PER_PAGE:
        return None,None,({'message':f'page must be at least 1 and per_page between 1 and {MAX_PER_PAGE}'},400)
    return page,per_page,None


def paginate(query,page,per_page):
    """Return (rows, meta) for one page of a query."""
    result=query.paginate(page=page,per_page=per_page,error_out=False)
    return result.items,{'page':page,'per_page':per_page,'total':result.total,'pages':result.pages}

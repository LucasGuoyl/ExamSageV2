"""Forward-only study priorities and paired, year-by-year checks.

Use the course snapshot's existing paper and topic eligibility rules. The two
fixed policies see exactly the same parent questions. A sparse year is never
treated as an observed zero, and a partial target never earns a score.
"""
from math import fsum

from .exam_outlook import _bounded_scope, _observations, _sources


HALF_LIFE = 3
MAX_FOLDS = 10
METHODS = ('frequency', 'recent')


def _case_insensitive(coverage):
    return coverage.get('heading_only') or coverage.get('source_checked_questions')


def _train(store, scope, course, year, k, mode):
    train = _bounded_scope(scope, year, mode)
    annotation_cutoff = _bounded_scope(scope, year, 'strict').cutoff
    topics, years, coverage = _observations(store, train, lambda y: y < year, year-1, {},
                                            annotation_cutoff=annotation_cutoff)
    canonical = str.casefold if _case_insensitive(coverage) else str
    by_topic = {}
    for topic, parents in topics.items():
        observed = sorted({y for y, _, _ in parents})
        by_topic[topic] = {
            'topic':topic, 'years':observed, 'year_count':len(observed), 'question_count':len(parents),
        }

    def frequency(row):
        # Match the ordering published by get_exam_outlook.
        return (-row['year_count'], -row['question_count'], -row['years'][-1], canonical(row['topic']))

    def recent(row):
        # One vote per sitting year. A three-year gap halves a year's weight.
        weight = fsum(2 ** ((y - year + 1) / HALF_LIFE) for y in row['years'])
        return (-weight, *frequency(row))

    if train.strict_history and by_topic:
        docs = {d.id:d for d in store.manifest(train).documents}
        received = (store.metadata(train) or {}).get('received_on_utc')

    def select(order):
        rows = sorted(by_topic.values(), key=order)[:k]
        for row in rows:
            if 'sources' not in row:
                row['sources'] = _sources(store, scope, course, topics[row['topic']].values())
                if train.strict_history:
                    for ref in row['sources']:
                        ref['availability'] = docs[ref['document_id']].availability(received)
        return rows

    return {'training_years': years, 'coverage': coverage,
            'ranking': {'frequency':select(frequency), 'recent':select(recent)},
            'annotation_cutoff':annotation_cutoff.isoformat(),
            'availability_cutoff':train.cutoff.isoformat() if train.strict_history else None,
            'status':'ranked' if by_topic else 'insufficient'}


def _fold(store, scope, evaluation_scope, course, year, k, mode, analysis_date):
    # Finish both rankings before loading any records for this test year.
    before = _train(store, scope, course, year, k, mode)
    pages = {}
    target, _, coverage = _observations(store, evaluation_scope, lambda y: y == year, year, pages,
                                         annotation_cutoff=analysis_date)
    canonical = str.casefold if _case_insensitive(coverage) else str
    observed = sorted(target)
    observed_keys = {canonical(topic) for topic in observed}
    if not coverage['exam_papers']:
        status = 'no_target'
    elif before['status'] == 'insufficient':
        status = 'no_forecast'
    elif (not target or _case_insensitive(coverage) or coverage['papers_without_located_questions']
          or coverage['tagged_questions'] != coverage['parent_questions']):
        status = 'partial_target'
    else:
        status = 'compared'
    result = {'year':year, 'training_years':before['training_years'], 'status':status,
              'annotation_cutoff':before['annotation_cutoff'],
              'availability_cutoff':before['availability_cutoff'], 'observed':observed,
              'training_coverage':before['coverage'], 'target_coverage':coverage,
              # Locators stay bound to the caller's original grant, never a short-lived
              # historical view. Eligibility has already been enforced on both sides.
              'by_label':{label:_sources(store, scope, course, target[label].values())[0] for label in observed},
              'target_examples':_sources(store, scope, course, pages.values())}
    for method, ranked in before['ranking'].items():
        predicted = [r['topic'] for r in ranked]
        proposed = {canonical(label) for label in predicted}
        absent = sorted(label for label in predicted if canonical(label) not in observed_keys)
        result[method] = {
            'ranking':ranked, 'predicted':predicted,
            'hits':[label for label in observed if canonical(label) in proposed],
            'missed':[label for label in observed if canonical(label) not in proposed] if proposed else [],
            'absent':absent if status == 'compared' else [],
            'unresolved':absent if status != 'compared' else [],
        }
    return result


def _summary(folds, k):
    scored = [f for f in folds if f['status'] == 'compared']
    summary = {'attempted':len(folds), 'scored':len(scored),
               'partial':sum(f['status'] == 'partial_target' for f in folds),
               'abstained':sum(f['status'] == 'no_forecast' for f in folds)}
    for method in METHODS:
        requested = k * len(scored)
        hits = sum(len(f[method]['hits']) for f in scored)
        observed = sum(len(f['observed']) for f in scored)
        returned = sum(len(f[method]['predicted']) for f in scored)
        recall = [len(f[method]['hits']) / len(f['observed']) for f in scored]
        summary[method] = {
            'observed':observed, 'requested':requested, 'returned':returned, 'hits':hits,
            'missed':observed-hits, 'absent':returned-hits,
            'precision':hits / returned if returned else None,
            'precision_at_k':hits / requested if requested else None,
            'recall':hits / observed if observed else None,
            'recall_range':[min(recall), max(recall)] if recall else None,
        }
    return summary


def prepare_exam(store, scope, course_id, target_year, top_k=3, history_mode='paper_year'):
    """Compare exact topic labels, without selecting or tuning a winner after the fact."""
    if (type(target_year) is not int or not 1900 <= target_year <= 2200 or
            type(top_k) is not int or not 1 <= top_k <= 10 or history_mode not in ('paper_year', 'strict')):
        raise ValueError('Invalid year, topic count or history mode.')
    mode = 'strict' if scope.strict_history else history_mode
    forecast = _train(store, scope, course_id, target_year, top_k, mode)
    # Only include papers the student can see at the chosen forecast cutoff.
    # Reapply the narrower pre-exam limit separately for each training fold.
    permitted = _bounded_scope(scope, target_year, mode)
    years = forecast['training_years']
    analysis_date = _bounded_scope(scope, target_year, 'strict').cutoff
    folds = [_fold(store, scope, permitted, course_id, y, top_k, mode, analysis_date) for y in years[-MAX_FOLDS:]]
    return {**forecast, 'course_id':course_id, 'snapshot':scope.snapshot,
            'target_year':target_year, 'history_mode':mode, 'top_k':top_k,
            'half_life_years':HALF_LIFE, 'folds':folds, 'summary':_summary(folds, top_k),
            'earlier_folds_omitted':max(0,len(years) - MAX_FOLDS)}

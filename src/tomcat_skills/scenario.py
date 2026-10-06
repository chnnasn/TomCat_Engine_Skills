"""Run versioned JSON automation scenarios, without desktop input synthesis."""
import argparse
import json
from pathlib import Path
import time

from .client import Client
from .tools import BY_NAME, READ_ONLY


def lookup(value, path):
    for key in path.split('.'):
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def resolve(value, saved):
    if isinstance(value, dict):
        if set(value) == {'$ref'}:
            return lookup(saved, value['$ref'])
        return {key: resolve(item, saved) for key, item in value.items()}
    if isinstance(value, list):
        return [resolve(item, saved) for item in value]
    return value


def run(document, client):
    if not isinstance(document, dict) or set(document) != {'version', 'steps'} or document['version'] != 1:
        raise ValueError('Expected {version: 1, steps: [...]}')
    if not isinstance(document['steps'], list) or len(document['steps']) > 10000:
        raise ValueError('steps must be an array of at most 10000 operations')
    saved, report = {}, []
    for index, step in enumerate(document['steps']):
        try:
            if not isinstance(step, dict) or set(step) - {'tool','arguments','save_as','expect_error','wait_until','timeout_seconds'}:
                raise ValueError('Unknown scenario step fields')
            name = step['tool']
            if name not in BY_NAME:
                raise ValueError('Unknown tool: ' + name)
            if 'save_as' in step:
                key = step['save_as']
                if not isinstance(key, str) or not key or '.' in key or key in saved:
                    raise ValueError('save_as must be a unique nonempty name without dots')
            wait = step.get('wait_until')
            if wait is not None and (name not in READ_ONLY or not isinstance(wait, dict) or set(wait) != {'path','equals'}):
                raise ValueError('Only read-only tools may be polled with wait_until={path,equals}')
            timeout = float(step.get('timeout_seconds', 120))
            if not 0 < timeout <= 3600:
                raise ValueError('timeout_seconds must be 0..3600')
            arguments = resolve(step.get('arguments', {}), saved)
            deadline = time.monotonic() + timeout
            while True:
                result = client.call(name, arguments)
                if not result.get('ok') or wait is None or lookup(result['data'], wait['path']) == wait['equals']:
                    break
                if time.monotonic() >= deadline:
                    result = {'ok': False, 'error': {'code': 'WAIT_TIMEOUT', 'message': 'Read condition was not reached', 'last_result': result}}
                    break
                time.sleep(.1)
            expected = step.get('expect_error')
            passed = result.get('ok') if expected is None else not result.get('ok') and result.get('error', {}).get('code') == expected
            report.append({'step': index, 'tool': name, 'passed': bool(passed), 'result': result})
            if not passed:
                return {'ok': False, 'steps': report}
            if 'save_as' in step:
                saved[key] = result.get('data', result.get('error'))
        except (KeyError, IndexError, TypeError, ValueError) as error:
            report.append({'step': index, 'passed': False, 'error': str(error)})
            return {'ok': False, 'steps': report}
    return {'ok': True, 'steps': report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenario', type=Path)
    parser.add_argument('--project')
    parser.add_argument('--config')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    try:
        result = run(json.loads(args.scenario.read_text(encoding='utf-8-sig')), Client(project=args.project, config=args.config))
    except (ValueError, OSError) as error:
        result = {'ok': False, 'error': str(error)}
    output = json.dumps(result, ensure_ascii=False, indent=2)
    if args.report:
        args.report.write_text(output + '\n', encoding='utf-8')
    print(output)
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

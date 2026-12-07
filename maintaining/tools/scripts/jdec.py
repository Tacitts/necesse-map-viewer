#!/usr/bin/env python3
"""Pseudo-decompiler for javap -c -p -constants output: turns each method into goto-style pseudo Java."""
import sys, re, subprocess
def short(t):
    t = re.sub(r'necesse/[\w/]+/', '', t); t = re.sub(r'java/[\w/]+/', '', t)
    return t.replace('/', '.')
def sig_argc(desc):
    a = desc[desc.index('(')+1:desc.index(')')]
    n = 0; i = 0
    while i < len(a):
        c = a[i]
        if c == 'L': i = a.index(';', i)
        elif c == '[': i += 1; continue
        n += 1; i += 1
    return n, desc[desc.index(')')+1:] != 'V'
BIN = {'add':'+','sub':'-','mul':'*','div':'/','rem':'%','and':'&','or':'|','xor':'^','shl':'<<','shr':'>>','ushr':'>>>'}
CMP = {'eq':'==','ne':'!=','lt':'<','ge':'>=','gt':'>','le':'<='}
class Stk(list):
    def pop(self, *a):
        return list.pop(self, *a) if len(self) else '?'
def dec_method(lines, static):
    out = []; st = Stk()
    def V(n): return 'this' if (n == 0 and not static) else 'v%d' % n
    def flush():
        while st: out.append('    // stack: ' + st.pop(0))
    targets = set()
    for l in lines:
        m = re.search(r'\b(?:if\w*|goto|ifnull|ifnonnull)\s+(\d+)', l)
        if m: targets.add(int(m.group(1)))
    for l in lines:
        m = re.match(r'\s*(\d+): (\w+)\s*(.*)', l)
        if not m: continue
        pc, op, arg = int(m.group(1)), m.group(2), m.group(3)
        cm = re.search(r'//\s*(.*)$', arg); com = cm.group(1) if cm else ''
        if pc in targets:
            if st: out.append('    // (stack at label: %s)' % ', '.join(st))
            out.append('L%d:' % pc)
        def emit(s): out.append('  %s' % s)
        mm = re.match(r'([ailfd])load(?:_(\d))?$', op)
        if mm: st.append(V(int(mm.group(2) if mm.group(2) else arg.split()[0]))); continue
        mm = re.match(r'([ailfd])store(?:_(\d))?$', op)
        if mm: n = int(mm.group(2) if mm.group(2) else arg.split()[0]); emit('%s = %s;' % (V(n), st.pop() if st else '?')); continue
        mm = re.match(r'([ailfd])const_(m1|\d)$', op)
        if mm: v = mm.group(2); v = '-1' if v == 'm1' else v; st.append(v + ('f' if mm.group(1)=='f' else 'L' if mm.group(1)=='l' else 'd' if mm.group(1)=='d' else '')); continue
        if op == 'aconst_null': st.append('null'); continue
        if op in ('bipush', 'sipush'): st.append(arg.split()[0]); continue
        if op.startswith('ldc'):
            c = com
            c = re.sub(r'^(String|float|int|long|double|class)\s+', lambda q: '' if q.group(1) in ('int',) else ('"' if q.group(1)=='String' else '') , c)
            if com.startswith('String'): c = '"' + com[7:] + '"'
            elif com.startswith('float'): c = com[6:] + ('' if com[6:].endswith('f') else 'f')
            elif com.startswith('long'): c = com[5:] + 'L'
            elif com.startswith('double'): c = com[7:] + 'd'
            elif com.startswith('class'): c = short(com[6:]) + '.class'
            st.append(c); continue
        if op == 'iinc': a = arg.split(); emit('%s += %s;' % (V(int(a[0].rstrip(','))), a[1])); continue
        mm = re.match(r'([ilfd])(add|sub|mul|div|rem|and|or|xor|shl|shr|ushr)$', op)
        if mm: b = st.pop(); a = st.pop(); st.append('(%s %s %s)' % (a, BIN[mm.group(2)], b)); continue
        mm = re.match(r'([ilfd])neg$', op)
        if mm: st.append('(-%s)' % st.pop()); continue
        mm = re.match(r'([ilfd])2([ilfdbcs])$', op)
        if mm: st.append('(%s)%s' % ({'i':'int','l':'long','f':'float','d':'double','b':'byte','c':'char','s':'short'}[mm.group(2)], st.pop())); continue
        if op in ('lcmp', 'fcmpl', 'fcmpg', 'dcmpl', 'dcmpg'): b = st.pop(); a = st.pop(); st.append('cmp(%s,%s)' % (a, b)); continue
        mm = re.match(r'if_[ia]cmp(eq|ne|lt|ge|gt|le)$', op)
        if mm: b = st.pop(); a = st.pop(); flush(); emit('if (%s %s %s) goto L%s;' % (a, CMP[mm.group(1)], b, arg.split()[0])); continue
        mm = re.match(r'if(eq|ne|lt|ge|gt|le)$', op)
        if mm:
            a = st.pop(); flush(); t = arg.split()[0]
            cm2 = re.match(r'cmp\((.*),(.*)\)$', a)
            if cm2: emit('if (%s %s %s) goto L%s;' % (cm2.group(1), CMP[mm.group(1)], cm2.group(2), t))
            else: emit('if (%s %s 0) goto L%s;' % (a, CMP[mm.group(1)], t))
            continue
        if op in ('ifnull', 'ifnonnull'): a = st.pop(); flush(); emit('if (%s %s null) goto L%s;' % (a, '==' if op == 'ifnull' else '!=', arg.split()[0])); continue
        if op == 'goto': flush(); emit('goto L%s;' % arg.split()[0]); continue
        if op in ('ireturn','lreturn','freturn','dreturn','areturn'): emit('return %s;' % st.pop()); continue
        if op == 'return': flush(); emit('return;'); continue
        if op == 'athrow': emit('throw %s;' % st.pop()); continue
        if op == 'pop': emit('%s;' % st.pop()); continue
        if op == 'pop2': emit('%s;' % st.pop()); continue
        if op == 'dup': st.append(st[-1] if st else '?'); continue
        if op == 'dup_x1': a = st.pop(); b = st.pop(); st.extend([a, b, a]); continue
        if op == 'dup2': st.append(st[-1] if st else '?'); continue
        if op == 'new': st.append('new ' + short(com.replace('class ', ''))); continue
        if op == 'checkcast': st.append('((%s)%s)' % (short(com.replace('class ', '')).split('.')[-1], st.pop())); continue
        if op == 'instanceof': st.append('(%s instanceof %s)' % (st.pop(), short(com.replace('class ', '')).split('.')[-1])); continue
        if op == 'arraylength': st.append('%s.length' % st.pop()); continue
        if op in ('newarray', 'anewarray'): st.append('new %s[%s]' % (short(com.replace('class ', '')) if com else arg.split()[0], st.pop())); continue
        mm = re.match(r'([ilfdabcs])aload$', op)
        if mm: i = st.pop(); a = st.pop(); st.append('%s[%s]' % (a, i)); continue
        mm = re.match(r'([ilfdabcs])astore$', op)
        if mm: v = st.pop(); i = st.pop(); a = st.pop(); emit('%s[%s] = %s;' % (a, i, v)); continue
        if op in ('getfield', 'getstatic', 'putfield', 'putstatic'):
            fm = re.search(r'Field (?:([\w/$]+)\.)?([\w$]+):', com); owner = short(fm.group(1)).split('.')[-1] if fm.group(1) else ''; f = fm.group(2)
            if op == 'getfield': st.append('%s.%s' % (st.pop(), f))
            elif op == 'getstatic': st.append('%s.%s' % (owner or 'this', f))
            elif op == 'putfield': v = st.pop(); o = st.pop(); emit('%s.%s = %s;' % (o, f, v))
            else: emit('%s.%s = %s;' % (owner or 'static', f, st.pop()))
            continue
        if op.startswith('invoke'):
            if op == 'invokedynamic':
                im = re.search(r'InvokeDynamic #(\d+):(\w+):(\(.*?\)\S+)', com); n, r = sig_argc(im.group(3))
                args = [st.pop() for _ in range(n)][::-1]; tg = BSM.get(int(im.group(1)), im.group(2))
                st.append('LAMBDA[%s](%s)' % (tg, ', '.join(args))); continue
            im = re.search(r'(?:Interface)?Method (?:("?[\w/$\[;]+"?)\.)?("?[\w<>$]+"?):(\(.*?\)\S+)', com)
            owner, name, desc = (im.group(1) or '').strip('"') or None, im.group(2).strip('"'), im.group(3)
            n, r = sig_argc(desc); args = [st.pop() for _ in range(n)][::-1]
            ow = short(owner).split('.')[-1] if owner else ''
            if op == 'invokestatic': call = '%s.%s(%s)' % (ow or 'this', name, ', '.join(args))
            else:
                recv = st.pop()
                if name == '<init>':
                    # constructor: replace the "new X" dup'ed value
                    call = None
                    if st and st[-1] == recv: st[-1] = '%s(%s)' % (recv, ', '.join(args))
                    elif recv.startswith('new '): emit('%s(%s);' % (recv, ', '.join(args)))
                    else: emit('%s.<init>(%s);' % (recv, ', '.join(args)))
                    continue
                call = '%s.%s(%s)' % (recv, name, ', '.join(args))
            if r: st.append(call)
            else: emit(call + ';')
            continue
        if op in ('tableswitch', 'lookupswitch'): flush(); emit('switch(%s) ... %s' % (st.pop() if st else '?', arg)); continue
        if op in ('monitorenter', 'monitorexit'): st.pop(); continue
        emit('/* %s %s */' % (op, arg))
    return out
BSM = {}
def main():
    cp, cls = sys.argv[1], sys.argv[2]; only = sys.argv[3] if len(sys.argv) > 3 else None
    v = subprocess.run(['javap', '-v', '-p', '-cp', cp, cls], capture_output=True, text=True).stdout
    if 'BootstrapMethods:' in v:
        bs = v[v.index('BootstrapMethods:'):]
        for m in re.finditer(r'(?m)^  (\d+): #\d+ REF_invokeStatic ([^\n]*)\n    Method arguments:\n((?:      [^\n]*\n)*)', bs):
            tgt = [l for l in m.group(3).split('\n') if 'REF_' in l]
            if 'StringConcatFactory' in m.group(2): BSM[int(m.group(1))] = 'concat'
            elif tgt:
                t = re.search(r'REF_\w+ ([\w/$]+)\.([\w$<>"]+):', tgt[0])
                if t: BSM[int(m.group(1))] = short(t.group(1)).split('.')[-1] + '::' + t.group(2)
    txt = subprocess.run(['javap', '-c', '-p', '-constants', '-cp', cp, cls], capture_output=True, text=True).stdout
    # switch tables span lines; keep them joined
    txt = re.sub(r'(tableswitch|lookupswitch)\s*\{([^}]*)\}', lambda m: m.group(1) + ' {' + ' '.join(m.group(2).split()) + '}', txt)
    blocks = re.split(r'\n(?=  \S[^\n]*;\n    Code:)', txt)
    head = blocks[0].split('\n')
    if not only: print('\n'.join(l for l in head if not l.startswith('Picked')))
    for b in blocks[1:]:
        ls = b.split('\n'); sig = ls[0].strip()
        if only and only not in sig: continue
        static = ' static ' in ' ' + sig
        code = [l for l in ls[2:] if re.match(r'\s+\d+: ', l)]
        print('\n' + short(sig)); print('\n'.join(dec_method(code, static)))
main()

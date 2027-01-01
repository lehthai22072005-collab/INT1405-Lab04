import threading
import time
if __package__:
    from .core import Engine,Worker,Cluster,LabError
else:
    from core import Engine,Worker,Cluster,LabError


class ElectionWorker(Worker):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.leader='P5';self.electing=False;self.generation=0

    def state(self):return dict(leader=self.leader,electing=self.electing,priority=int(self.actor[1:]),algorithm='Bully')

    def start_election(self):
        with self.lock:
            if self.electing:return
            self.electing=True;self.generation+=1
        threading.Thread(target=self.election,daemon=True).start()

    def election(self):
        try:
            higher=[p for p in self.peers if int(p[1:])>int(self.actor[1:])];answered=[]
            self.event('ELECTION','Bắt đầu bầu chọn; gửi đến ID cao hơn',targets=higher)
            for peer in higher:
                try:
                    self.call(peer,'ELECTION',source=self.actor);answered.append(peer)
                    self.event('OK',f'{peer} còn sống và sẽ tiếp tục bầu chọn')
                except LabError:self.event('TIMEOUT',f'{peer} không phản hồi')
            if not answered:
                with self.lock:self.leader=self.actor
                self.event('COORDINATOR',f'{self.actor} trở thành leader')
                for peer in self.peers:
                    if peer==self.actor:continue
                    try:self.call(peer,'COORDINATOR',leader=self.actor)
                    except LabError:pass
            else:time.sleep(.8)
        finally:
            with self.lock:self.electing=False

    def background(self):
        while True:
            time.sleep(.65)
            with self.lock:leader=self.leader
            if int(leader[1:])<int(self.actor[1:]):self.start_election();continue
            if leader==self.actor:continue
            try:self.call(leader,'PING')
            except LabError:
                self.event('HEARTBEAT_TIMEOUT',f'Không nhận heartbeat từ {leader}')
                self.start_election()

    def handle(self,op,data):
        if op=='ELECTION':
            self.event('RECV_ELECTION',f"Nhận ELECTION từ {data.get('source')}")
            self.start_election();return dict(reply='OK')
        if op=='TRIGGER':self.start_election();return dict(message='Đã khởi động election.')
        if op=='COORDINATOR':
            leader=data['leader']
            if leader not in self.peers:raise LabError('Leader không hợp lệ.')
            if int(leader[1:])<int(self.actor[1:]):
                self.start_election();return dict(leader=self.leader)
            with self.lock:self.leader=leader
            self.event('LEADER',f'Ghi nhận leader {leader}')
            if int(leader[1:])<int(self.actor[1:]):self.start_election()
            return dict(leader=self.leader)
        raise LabError('Operation không hợp lệ.')


class Lab(Engine):
    config=dict(number=4,title='Distributed Leader Election',subtitle='5 tiến trình TCP · Bully · Heartbeat',port=5104,
        scenarios=[['start','01 · Khởi động 5 node'],['crash_leader','02 · Tắt leader'],['recover','03 · P5 quay lại']],
        fields=[dict(name='node',label='Node',type='select',options=['P2','P1','P3','P4','P5'])],
        actions=[['elect','Bắt đầu election'],['stop','Ngắt node'],['restart','Bật lại node'],['reset','Reset']],
        note='P5 bị tắt thật. Heartbeat ở các node tự phát hiện lỗi và chạy Bully; dashboard không chỉ định leader thay chúng.')

    def __init__(self):super().__init__();self.cluster=Cluster(ElectionWorker,[f'P{i}' for i in range(1,6)])

    def wait_leader(self):
        until=time.monotonic()+7
        while time.monotonic()<until:
            states=self.cluster.states();alive=[p for p,s in states.items() if s]
            if not alive:return None
            leaders={s['leader'] for s in states.values() if s}
            if len(leaders)==1 and next(iter(leaders)) in alive and next(iter(leaders))==max(alive):return next(iter(leaders))
            time.sleep(.15)
        return 'Đang bầu chọn'

    def action(self,action,data):
        node=data.get('node','P2')
        if action=='start':self.cluster.start_all();self.cluster.call('P5','TRIGGER');return dict(leader=self.wait_leader())
        if action=='reset':self.cluster.close();self.events.clear();self.last={};self.links=[];return dict(message='Đã dừng các node. Bấm khởi động để tạo lại nhóm.')
        if action=='crash_leader':
            states=self.cluster.states();live=[s for s in states.values() if s]
            if not live:raise LabError('Khởi động nhóm trước.')
            leader=live[0]['leader'];self.cluster.stop(leader);self.event('CRASH',f'Đã kill tiến trình leader {leader}')
            return dict(crashed=leader,leader=self.wait_leader())
        if action=='recover':node='P5';action='restart'
        self.check_actor(node)
        if action=='stop':self.cluster.stop(node);self.event('CRASH',f'Đã ngắt {node}');return dict(leader=self.wait_leader())
        if action=='restart':self.cluster.start(node);self.cluster.call(node,'TRIGGER');return dict(leader=self.wait_leader())
        if action=='elect':self.cluster.call(node,'TRIGGER');return dict(leader=self.wait_leader())
        raise LabError('Thao tác không hợp lệ.')

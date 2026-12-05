import subprocess
from unittest.mock import Mock, patch
from test_fleet import FleetTests, m

class OfflineTests(FleetTests):
 def test_skip_first_then_second(self):
  self.f.fetch_offer.return_value['version']='2025.1-test7'
  self.f.start();self.cs[0].job.side_effect=m.RouterUnreachable('offline')
  out=self.f.execute('tick')
  self.assertEqual(out['phase'],'RUNNING');self.assertTrue(out['notify'])
  self.cs[0].execute.assert_not_called();self.assertEqual(self.f.s['index'],1)
  self.f.execute('tick');out=self.f.execute('tick')
  self.assertEqual(out['phase'],'SUCCESS');self.assertIn('uebersprungen',out['message'])
  self.assertIn('mango-zuhause',out['message']);self.cs[1].execute.assert_not_called()
 def test_all_offline_not_updated(self):
  self.f.start()
  for c in self.cs:c.job.side_effect=m.RouterUnreachable('offline')
  self.f.execute('tick');out=self.f.execute('tick')
  self.assertEqual(out['phase'],'SUCCESS');self.assertEqual(len(self.f.s['skipped']),2)
  self.assertNotIn('Aktualisiert',out['message'])
 def test_current_disappears_before_health(self):
  self.f.fetch_offer.return_value['version']='2025.1-test7';self.f.start();self.f.tick()
  self.cs[0].ssh.side_effect=m.RouterUnreachable('offline')
  self.assertEqual(self.f.execute('tick')['phase'],'RUNNING');self.assertEqual(self.f.s['index'],1)
 def test_security_failure_never_skips(self):
  self.f.fetch_offer.return_value['version']='2025.1-test7';self.f.start();self.f.tick()
  self.cs[0].ssh.side_effect=None;self.cs[0].ssh.return_value='HEALTH=FAIL'
  self.assertEqual(self.f.execute('tick')['phase'],'ERROR');self.assertEqual(self.f.s['index'],0)
 def test_auth_failure_never_skips(self):
  self.f.start();self.cs[0].job.side_effect=RuntimeError('Authentication failed')
  self.assertEqual(self.f.execute('tick')['phase'],'ERROR');self.assertEqual(self.f.s['index'],0)
 def test_active_transport_failure_never_skips(self):
  self.f.start();self.cs[0].execute.return_value={'phase':'CHECKING'};self.f.tick()
  self.cs[0].execute.side_effect=m.RouterUnreachable('offline')
  self.assertEqual(self.f.execute('tick')['phase'],'ERROR');self.assertEqual(self.f.s['index'],0)
 def test_busy_router_never_skips(self):
  self.f.start();self.cs[0].s['phase']='INSTALLING'
  self.cs[0].job.side_effect=m.RouterUnreachable('offline')
  self.assertEqual(self.f.execute('tick')['phase'],'ERROR');self.cs[0].job.assert_not_called()
 def test_skip_survives_reload_and_later_error(self):
  self.f.start();self.cs[0].job.side_effect=m.RouterUnreachable('offline');self.f.tick()
  new=m.Fleet(self.f.c);new.controller=lambda i:self.cs[i]
  self.cs[1].job.side_effect=RuntimeError('key error')
  out=new.execute('tick');self.assertEqual(out['phase'],'ERROR')
  self.assertIn('uebersprungen: mango-zuhause',out['message'])
 def test_transport_classification(self):
  c=m.Controller({'router_id':'mango-test'},self.f.path.parent/'x.json');c.argv=Mock(return_value=['ssh'])
  for reason in ['Connection refused','Connection timed out','No route to host','Network is unreachable','Host is unreachable']:
   with self.subTest(reason=reason),patch.object(m.subprocess,'run',return_value=subprocess.CompletedProcess([],255,b'',f'ssh: connect to host 172.30.33.2 port 2222: {reason}\n'.encode())):
    with self.assertRaises(m.RouterUnreachable):c.ssh('job')
  for error in ['Permission denied (publickey).','Host key verification failed.','WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!','Connection closed by 172.30.33.2 port 2222','ssh: Could not resolve hostname broken: Name or service not known']:
   with self.subTest(error=error),patch.object(m.subprocess,'run',return_value=subprocess.CompletedProcess([],255,b'',error.encode())):
    try:c.ssh('job')
    except m.RouterUnreachable:self.fail('Security/unknown error was skipped')
    except RuntimeError:pass
    else:self.fail('Error accepted')
 def test_unknown_timeout_stops(self):
  c=m.Controller({'router_id':'mango-test'},self.f.path.parent/'x.json');c.argv=Mock(return_value=['ssh'])
  with patch.object(m.subprocess,'run',side_effect=subprocess.TimeoutExpired('ssh',12)):
   with self.assertRaises(subprocess.TimeoutExpired):c.ssh('job')
 def test_success_and_large_output(self):
  c=m.Controller({'router_id':'mango-test'},self.f.path.parent/'x.json');c.argv=Mock(return_value=['ssh'])
  with patch.object(m.subprocess,'run',return_value=subprocess.CompletedProcess([],0,b'HEALTH=OK\n',b'warning')):
   self.assertEqual(c.ssh('health'),'HEALTH=OK\n')
  with patch.object(m.subprocess,'run',return_value=subprocess.CompletedProcess([],0,b'x'*65537,b'')):
   with self.assertRaises(RuntimeError):c.ssh('health')

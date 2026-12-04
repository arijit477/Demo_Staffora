import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { X } from 'lucide-react';
import { listNotifications } from '@/services/notificationsApi';
import { Modal } from '@/components/ui/Modal';
import { Button } from '@/components/ui/Button';
import { Loader } from '@/components/ui/Loader';

export function NotificationPanel({ onClose }: { onClose: () => void }) {
  const query = useQuery({
    queryKey: ['notifications', 'preview'],
    queryFn: () => listNotifications({ page: 1, page_size: 5 }),
  });
  return (
    <Modal label="Recent notifications" onClose={onClose}>
      <section className="p-5">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-lg font-semibold">Recent notifications</h2>
          <Button
            variant="ghost"
            aria-label="Close notifications"
            onClick={onClose}
          >
            <X size={16} />
          </Button>
        </div>
        {query.isLoading ? (
          <Loader label="Loading notifications…" />
        ) : query.isError ? (
          <Button variant="outline" onClick={() => void query.refetch()}>
            Retry notifications
          </Button>
        ) : query.data?.items.length ? (
          <ul className="divide-y">
            {query.data.items.map((item) => (
              <li key={item.id} className="py-3 text-sm">
                <p className="font-semibold">{item.title}</p>
                <p>{item.message}</p>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm">No recent notifications.</p>
        )}
        <Link
          to="/notifications"
          onClick={onClose}
          className="mt-4 inline-block text-sm font-semibold text-primary-700"
        >
          Open notification centre
        </Link>
      </section>
    </Modal>
  );
}
